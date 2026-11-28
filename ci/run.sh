#!/usr/bin/env bash
# The same steps the CI workflow runs, for running before you push.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== lint";  sqlfluff lint warehouse/models warehouse/tests
echo "== build"; DBT_PROFILES_DIR=warehouse DBT_DUCKDB_PATH="${DBT_DUCKDB_PATH:-ci.duckdb}" \
                 dbt build --project-dir warehouse --no-use-colors --quiet
echo "== all checks passed"
