import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_local_ci_passes(tmp_path):
    env = {**os.environ, "DBT_DUCKDB_PATH": str(tmp_path / "t.duckdb")}
    p = subprocess.run(["bash", "ci/run.sh"], cwd=ROOT, env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr


def test_every_bad_change_is_stopped():
    p = subprocess.run([sys.executable, "ci/bad_changes.py"], cwd=ROOT, capture_output=True, text=True)
    lines = p.stdout.splitlines()[1:]
    stopped = {ln.split("  ")[0].strip(): ("lint" in ln.split()[-6:] or "build" in ln) for ln in lines}
    assert len(lines) == 7
    for ln in lines:
        if ln.startswith("no change"):
            assert "FAIL" not in ln
        else:
            assert "FAIL" in ln, ln
