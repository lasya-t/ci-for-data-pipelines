# ci-for-data-pipelines

Continuous integration for a dbt project: every pull request is linted with sqlfluff and built end to end
with `dbt build` on DuckDB (seeds, models, contracts and tests, in dependency order). Any failure fails the
pull request. The interesting part is checking which mistakes that actually catches.

## The project

A small telecom orders warehouse in `warehouse/`:

- **seeds:** raw orders (500), customers (120), plans
- **staging:** `stg_orders`, `stg_customers` (casts, lower-cased status)
- **marts:** `fct_orders` (orders joined to plans and customers, with an **enforced contract** on column names and
  types) and `customer_revenue` (completed orders per customer)
- **tests:** unique/not-null keys, accepted status values, and two singular tests. Total revenue must equal
  completed order amounts, and every fact amount must match its source order.

DuckDB means CI needs no database server: the warehouse is a file created inside the job.

## What CI runs

`.github/workflows/ci.yml`, two jobs:

1. **lint:** `sqlfluff lint` with the DuckDB dialect and dbt's Jinja built-ins (`.sqlfluff`)
2. **build** (after lint passes): `dbt build`, then `pytest`

`ci/run.sh` runs the same steps locally before you push.

## Which mistakes it stops

`python ci/bad_changes.py` copies the project, applies one realistic bad change at a time, and runs both
steps:

| change | lint | build | stopped by |
|---|---|---|---|
| no change | pass | pass | – |
| keywords in capitals, trailing spaces | **FAIL** (CP01 keywords must be lower case) | pass | lint |
| join condition widened, rows fan out | pass | **FAIL**: 500 duplicate `order_id`s | unique test |
| status no longer lower-cased upstream | pass | **FAIL**: 3 unexpected status values | accepted values |
| column renamed in a contracted model | pass | **FAIL**: compilation error, contract mismatch | contract |
| revenue counts pending orders too | pass | **FAIL** | revenue reconciliation test |
| amounts rounded to whole dollars in the fact table | pass | **FAIL**: 496 rows differ from source | source reconciliation test |

- **Lint catches style, nothing else.** It's cheap and keeps diffs readable, but every bug that changes numbers
  sailed through it.
- **Generic tests catch structural breakage:** a fan-out join shows up as duplicate keys, a changed upstream
  value as an unexpected category.
- **The contract catches a renamed column before downstream users do.** Without it, the rename builds fine and
  breaks every dashboard that selected `amount_usd`.
- **Business rules need their own tests.** The first run of this experiment let the rounding change through:
  the revenue test compared the mart with the fact table, and both were rounded the same way. A test that
  reconciles the fact table with the *source* closed that gap. It's the last commit in the history.

## Run

```
pip install -r requirements.txt
bash ci/run.sh                 # lint + build, as CI does
python ci/bad_changes.py       # the table above (about a minute)
pytest -q
```

## Limits

A full `dbt build` on every pull request is fine at this size. On a large project you'd build only modified models
and their children (`dbt build --select state:modified+` against the production manifest), which needs that
manifest stored somewhere CI can read.
