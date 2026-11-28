"""Apply realistic bad changes to a copy of the project, one at a time, and see which CI step stops each one.

    python ci/bad_changes.py
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHANGES = {
    "no change": [],
    "keywords in capitals, trailing spaces": [
        ("models/marts/customer_revenue.sql", "group by customer_id, region", "GROUP BY customer_id, region   ")],
    "join customers on region instead of id (fan-out)": [
        ("models/marts/fct_orders.sql", "on o.customer_id = c.customer_id",
         "on o.customer_id = c.customer_id or c.region = 'north'")],
    "status no longer lower-cased upstream": [
        ("models/staging/stg_orders.sql", "lower(status) as status", "upper(status) as status")],
    "column renamed in a contracted model": [
        ("models/marts/fct_orders.sql", "o.amount_usd,", "o.amount_usd as amount,")],
    "revenue counts pending orders too": [
        ("models/marts/customer_revenue.sql", "where status = 'completed'", "where status != 'cancelled'")],
    "amounts rounded to whole dollars in the fact table": [
        ("models/marts/fct_orders.sql", "o.amount_usd,", "round(o.amount_usd) as amount_usd,")],
}


def run(cmd, cwd, env=None) -> tuple[bool, str]:
    p = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True)
    out = [re.sub(r"^\d\d:\d\d:\d\d\s+", "", ln.strip()) for ln in (p.stdout + p.stderr).splitlines()]
    msg = next((ln for ln in out if ln.startswith("L:")), None) or \
        next((ln for ln in out if " FAIL " in ln or "Error in" in ln), out[-1] if out else "")
    return p.returncode == 0, re.sub(r"\s*\.{3,}.*", "", msg)[:110]


def main() -> int:
    rows = []
    for name, edits in CHANGES.items():
        tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "warehouse", tmp / "warehouse", ignore=shutil.ignore_patterns("target", "logs"))
        shutil.copy(ROOT / ".sqlfluff", tmp / ".sqlfluff")
        for rel, old, new in edits:
            f = tmp / "warehouse" / rel
            text = f.read_text()
            assert old in text, (name, old)
            f.write_text(text.replace(old, new))
        lint_ok, lint_msg = run(["sqlfluff", "lint", "warehouse/models", "warehouse/tests"], tmp)
        build_ok, build_msg = run(["dbt", "build", "--project-dir", "warehouse", "--no-use-colors"], tmp,
                                  {"DBT_PROFILES_DIR": str(tmp / "warehouse"), "DBT_DUCKDB_PATH": str(tmp / "ci.duckdb")})
        caught = "lint" if not lint_ok else ("dbt build" if not build_ok else "-")
        rows.append((name, "pass" if lint_ok else "FAIL", "pass" if build_ok else "FAIL", caught,
                     lint_msg if not lint_ok else (build_msg if not build_ok else "")))
        shutil.rmtree(tmp, ignore_errors=True)
    w = max(len(r[0]) for r in rows)
    print(f"{'change':<{w}}  lint  build  stopped by  first message")
    for r in rows:
        print(f"{r[0]:<{w}}  {r[1]:<4}  {r[2]:<5}  {r[3]:<10}  {r[4]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
