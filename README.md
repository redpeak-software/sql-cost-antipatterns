# 10 SQL & dbt Anti-Patterns That Burn Snowflake & BigQuery Budgets

Ten pairs of SQL files exercise all 14 QueryTroll rules. Each pair isolates a review decision, shows the SQL change and gives a reproducible cost estimate. The runner parses SQL locally with synthetic metadata. It never connects to a warehouse or executes dbt.

## Try it now

- **QueryTroll Founding Team (`$199/mo` or `$1,990/yr` — Live Now via Paddle):** Enforce monthly USD budget caps and block costly Snowflake/BigQuery/dbt pull requests automatically at **[querytroll.com/pricing](https://querytroll.com/pricing)**.
- **Zero-upload browser linter:** Paste any Snowflake or BigQuery SQL locally at [querytroll.com/sql-cost-linter](https://querytroll.com/sql-cost-linter).
- **Free MIT GitHub Marketplace Action:** Gate pull requests automatically with [QueryTroll SQL Cost Gate](https://github.com/marketplace/actions/querytroll-sql-cost-gate) ([`redpeak-software/querytroll-action`](https://github.com/redpeak-software/querytroll-action), `uses: redpeak-software/querytroll-action@v1`).
- **Free MIT Go Fast-CLI & CatBoost ML Predictor:** Scan `14,054` SQL models/sec with [`querytroll-go`](https://github.com/redpeak-software/querytroll-go) and forecast P50/P90 costs offline with [`querytroll-ml`](https://github.com/redpeak-software/querytroll-ml) (`pip install querytroll-ml`).
- **Hosted API / MCP Tool (`$0.05/audit`):** Run pay-per-audit checks via [Snowflake SQL Cost Auditor on Apify Store](https://apify.com/redpeaksoftware/redpeak-sql-cost-auditor).
- **Coding Agent Skills:** Install with `npx skills add redpeak-software/skills`.

## Run all 20 files

Use Python 3.10+ and a complete QueryTroll checkout at `../snowflake-cost-gate`, including its bundled parser and preview assets. Set `QUERYTROLL_DIR` if the checkout is elsewhere. From this directory run

```sh
python3 scripts/verify_benchmark.py
```

The runner invokes `run.py` once per file with a one-model manifest and the real project path. For 02 and 03 it supplies the fixed SQL as the previous revision of the bad model. Every fix also gets a separate review so unchanged SQL cannot slip through as a skipped model.

Free advisory mode reports **WARN** with exit 0 even for blocking rules. It shows at most three findings per review. The verifier checks the exact visible rule IDs, rejects hidden findings, and requires **PASS**, zero findings and exit 0 for each fix. Any mismatch fails the benchmark. With pytest installed, `python3 -m pytest -q tests/test_benchmark.py` also checks the prices below.

## Review the changes

Each case links to both files. The last column shows projected USD per run, rounded to cents. A clean result means the gate found no matching pattern. Validate the output schema, keys and late-arrival window before using a rewrite.

| Case | Engine | QueryTroll rules | Bad → fixed | Why it matters | USD/run |
|---|---|---|---|---|---:|
| [01 Forced refresh](cases/01_forced_refresh/) | Snowflake | SCG001, SCG003 | `full_refresh=true` → `false` | Forced rebuild bypasses the incremental filter. The input drops from 9,000 to 100 GB on a routine run. | $3.00 → $0.20 |
| [02 Lost incremental guard](cases/02_lost_guard/) | Snowflake | SCG002, SCG003 | Rank all updates → filter inside `is_incremental()` before ranking | The window function sees 120 GB of recent changes instead of 3,600 GB of history. | $1.20 → $0.20 |
| [03 Wide table rebuild](cases/03_wide_rebuild/) | Snowflake | SCG003, SCG008, SCG009 | `table` + `SELECT *` → incremental merge on `view_id` with three columns | A scheduled rebuild reads 7,200 GB. The date filter brings it to 240 GB. | $2.40 → $0.20 |
| [04 Every SKU in every basket](cases/04_catalog_product/) | Snowflake | SCG004, SCG005 | `DISTINCT` after `CROSS JOIN` → group basket SKUs, join on SKU | 100 lines × 5,000 products gives 500,000 candidate pairs. Deduplication still leaves unrelated categories. | $0.45 → $0.20 |
| [05 Oversized lookup job](cases/05_warehouse_size/) | Snowflake | SCG006 | `batch_xl` → `lookup_xs` | A 4 GB lookup fits inside the assumed 60-second minimum on both sizes. XL consumes 16 times the credits. | $0.80 → $0.05 |
| [06 Sort before rollup](cases/06_sort_before_rollup/) | Snowflake | SCG007 | CTE `ORDER BY` → sort only the final top 50 | Sorting 2,400 GB before grouping cannot determine the final ranking. The gate adds 25% work for that sort. | $1.00 → $0.80 |
| [07 Wrong partition column](cases/07_partition_key/) | BigQuery | BQ001 | `DATE(event_ts)` → `event_date` | Only the stored UTC date is the partition key. The estimate falls from 8 TiB to 32 GiB. | $50.00 → $0.20 |
| [08 Preview with LIMIT](cases/08_preview_limit/) | BigQuery | BQ002, BQ005 | `SELECT *` in a sorted CTE → three columns, final `ORDER BY … LIMIT 100` | Limiting the output leaves the 2 TiB scan exposed. The outer query needs its own ordering to select the latest rows. | $12.50 → $12.50 |
| [09 Every page per click](cases/09_page_lookup/) | BigQuery | BQ003 | `CROSS JOIN` pages → `JOIN` on `page_id` | 1,000 clicks × 10,000 pages produces 10 million combinations. A unique page key gives at most 1,000 matches. | $0.10 → $0.10 |
| [10 Unbounded MERGE target](cases/10_merge_target/) | BigQuery | BQ001, BQ004 | Source-only date filter → same constant on target in `ON` | An 8 GiB batch can probe a 4 TiB destination. With matching bounds the estimate counts 8 GiB on each side. | $25.05 → $0.10 |

### Two predicates worth checking

In [07](cases/07_partition_key/bad.sql), the table stores `event_date = DATE(event_ts)` in UTC. The gate recognizes date wrappers on the actual partition key, as [09](cases/09_page_lookup/fixed.sql) demonstrates. The missing filter in 07 comes from using a different column. If partitions track ingestion time, first account for late arrivals.

```sql
-- 07 bad
WHERE DATE(event_ts) = DATE '2026-10-01'
-- 07 fixed
WHERE event_date = DATE '2026-10-01'
```

In [10](cases/10_merge_target/fixed.sql), the source contains only the specified snapshot. Keep the equality across both sides of the merge. Adding a target bound that excludes valid source dates can cause duplicate inserts.

```sql
-- 10 bad
ON t.sku = s.sku AND t.snapshot_date = s.snapshot_date
-- 10 fixed
ON t.sku = s.sku AND t.snapshot_date = s.snapshot_date
   AND t.snapshot_date = DATE '2026-10-01'
```

In 04 and 09, `LATERAL FLATTEN` and `CROSS JOIN UNNEST` expand each row's own array. Both fixes preserve this expansion and constrain the separate lookup join. Check array lengths and lookup uniqueness independently.

## Reproduce the estimates

**Snowflake.** [Fixture inputs](metadata/snowflake.json) assume $3/credit, a fresh warehouse start per run and [Gen1 rates](https://docs.snowflake.com/en/user-guide/warehouses-overview). Seconds are the larger of 60 and `ceil(GB × work factor / GB per second)`. In 01 the Medium warehouse reads 9,000 GB at 10 GB/s. That gives 900 seconds × 4 credits/hour ÷ 3,600 × $3 = $3.00. A 100 GB read hits the 60-second minimum, or $0.20. In 04 the gate applies 4× for a Cartesian join and adds 0.5 for DISTINCT. These factors model possible extra work. Optimizers can eliminate work and shared warehouses change billing.

**BigQuery.** [Fixture inputs](metadata/bigquery.json) use [on-demand pricing](https://cloud.google.com/bigquery/pricing) of $6.25/TiB after the free allowance. In 07, 8 × $6.25 = $50.00 and 32 ÷ 1,024 × $6.25 ≈ $0.20. At one run a day for 30 days, the unrounded projections are $1,500.00 and $5.86. The gate takes pruned sizes from `filtered_gb`. It estimates neither per-column savings nor the cost of shuffling intermediate rows. That explains the equal prices in 08 and 09. Check [projection and LIMIT behavior](https://cloud.google.com/bigquery/docs/best-practices-performance-compute#avoid_select_) with a dry run and inspect the query plan for join growth.

## Use QueryTroll on a dbt pull request

Copy [this workflow](.github/workflows/querytroll-example.yml) into a dbt repository. On the base branch, place a reviewed copy of the gate at `.ci/querytroll/` and a sanitized cost snapshot at `.ci/metadata.json`. This example assumes both revisions track a current, sanitized `.ci/manifest.json` with the adapter, model paths, configs, dependencies and raw SQL. Include new models in the head manifest. Keep credentials and sensitive data out of these files.

The workflow reads proposed SQL from a separate checkout. It runs the base revision of the composite Action in advisory mode, uses read-only repository access and requires no custom secrets. Reports stay on the runner.

```yaml
name: QueryTroll SQL review
on:
  pull_request:
    paths: ['models/**', '.ci/manifest.json', 'dbt_project.yml', 'macros/**']
permissions:
  contents: read

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - name: Check out the trusted gate and baseline
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
        with:
          ref: ${{ github.event.pull_request.base.sha }}
          path: base
          persist-credentials: false
      - name: Check out proposed models
        uses: actions/checkout@de0fac2e4500dabe0009e67214ff5f5447ce83dd # v6.0.2
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          path: project
          persist-credentials: false
      - name: Review changed models
        uses: ./base/.ci/querytroll
        with:
          manifest: project/.ci/manifest.json
          base-manifest: base/.ci/manifest.json
          project: project
          metadata: base/.ci/metadata.json
          output: ${{ runner.temp }}/querytroll-${{ github.run_id }}-${{ github.run_attempt }}
          mode: advisory
```

## Hosted API / Paid MCP Tool (Pay-Per-Audit)

- **[Snowflake SQL Cost Auditor on Apify Store](https://apify.com/redpeaksoftware/redpeak-sql-cost-auditor)** — `$0.05/audit` pay-per-audit hosted REST API and MCP tool for automated SQL cost reviews without local setup.

## Related Tools & Skills

- **GitHub Marketplace Action:** [QueryTroll SQL Cost Gate](https://github.com/marketplace/actions/querytroll-sql-cost-gate) ([source](https://github.com/redpeak-software/querytroll-action))
- **Free Browser Linter:** [querytroll.com/sql-cost-linter](https://querytroll.com/sql-cost-linter)
- **Agent Skills CLI:** `npx skills add redpeak-software/skills`
- **IDE Extension (Open VSX — VS Code / Cursor / Windsurf):** [QueryTroll SQL Cost Linter](https://open-vsx.org/extension/redpeak-software/querytroll-sql-cost-linter)
- **Python CLI & MCP Server (PyPI):** `pip install querytroll` ([pypi.org/project/querytroll](https://pypi.org/project/querytroll/))
- **Paid Offline Developer & Ops Tools (itch.io):** [redpeaksoftware.itch.io](https://redpeaksoftware.itch.io/) (`$15–$39` instant download)
- **Publisher:** [Red Peak Software](https://redpeaksoftware.com/)

## License, Non-Affiliation & AS-IS Disclaimer

[MIT License](LICENSE) · © 2026 Red Peak Software LLC (Wyoming, USA).

**Independent Publisher & Non-Affiliation:** QueryTroll is independent software published by Red Peak Software LLC and is not affiliated with, endorsed by, or sponsored by Snowflake Inc., Google LLC (Google Cloud / BigQuery), dbt Labs, Inc., GitHub, Inc., or Apify Technologies s.r.o.

**AS-IS Notice:** Benchmark queries and cost projections are illustrative synthetic fixtures provided **AS IS** without warranty of any kind. Support: `support@querytroll.com`.
