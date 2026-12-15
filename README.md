# SME Training & AI ROI Warehouse

[![Classroom and warehouse](https://github.com/alexmontejodeluna/sme-training-roi-warehouse/actions/workflows/classroom.yml/badge.svg)](https://github.com/alexmontejodeluna/sme-training-roi-warehouse/actions/workflows/classroom.yml)

## Did the class hold at 90%? · Alejandro Montejo de Luna

**[Open the live simulator · ES](https://alexmontejodeluna.github.io/sme-training-roi-warehouse/)** · **[Teaching guide, cases and rubric · ES](transferencia/README.md)** · [Download the interactive lab](https://github.com/alexmontejodeluna/sme-training-roi-warehouse/raw/refs/heads/main/docs/index.html) · [Synthetic cases](transferencia/grupo.csv)

In a separate follow-up exercise, 27 of 30 people passed an assisted task and 18 of 20 passed a different task without an assistant a week later. Both rates are 90%. Can we claim that 80% of the original group passed the second task? Explore the ten missing outcomes before deciding. The exercise works offline and measures neither training impact nor financial return.

## Data warehouse


**Medallion (`Bronze → Silver → Gold`) SQL Star Schema analytics warehouse, dbt-style automated SQL data-quality assertions, and BI-ready KPI marts (Power BI / Looker Studio / Excel Power Query) for SME AI training cohorts and automation ROI.**

Training providers and SME digitalization programs receive fragmented raw CSV exports across LMS enrollments, module assessments, company profiles, and post-course automation surveys—filled with duplicate completion syncs, inconsistent sector casing (`"Retail"` / `"RETAIL "`), orphan foreign keys, negative hours, and out-of-range scores. **SME Training & AI ROI Warehouse** implements a reproducible, SQL-first Medallion pipeline in SQLite (`sql/01` through `sql/05`) that quarantines invalid rows, deduplicates events via SQL `ROW_NUMBER()` window functions, models a Kimball Star Schema (`dim_company`, `dim_learner`, `dim_module`, `fact_module_completions`, `fact_automation_roi`), validates 8 automated SQL assertions (0 failing rows), and exports clean Gold CSV marts ready for BI dashboards.

![SME Training & AI ROI Warehouse Dashboard](assets/warehouse_roi_overview.png)

---

## Quickstart (Run Locally in 30 Seconds)

```bash
git clone https://github.com/alexmontejodeluna/sme-training-roi-warehouse.git
cd sme-training-roi-warehouse

python -m venv .venv
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# macOS / Linux:        source .venv/bin/activate

pip install -e ".[dev]"

# 1. Generate messy raw CSVs, run Bronze -> Silver -> Gold SQL layers, enforce 8 SQL tests, export BI marts & chart
python -m sme_roi_warehouse.cli build

# 2. Verify idempotency, quarantine isolation, and SQL quality assertions
python -m pytest -v
```

Generated BI-ready outputs (`outputs/bi_marts/`):
- `mart_curriculum_funnel.csv` — Enrolled → Module 1–5 retention funnel & average assessment scores
- `mart_cohort_performance.csv` — Cohort-level certification rates & exam averages across C1–C6
- `mart_sector_roi.csv` — Year-1 AI automation ROI (%) and payback period (months) by SME sector
- `mart_data_quality_lineage.csv` — Bronze → Silver row counts, duplicates removed, and quarantined records

---

## Verified Gold Mart Results (Synthetic 60-SME / 1,080-Learner Program)

### 1. Sector AI Automation Financial ROI (`mart_sector_roi`)

| Sector | SMEs | Certified Learners | Deployed Automations | Monthly Hours Saved | Annual Labor Savings (€) | Total Investment (€) | Year-1 ROI | Payback |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Professional Services** | 10 | 110 | 36 | 931.1 h | €471,986 | €92,816 | **+408.5%** | **2.4 mo** |
| **Manufacturing** | 10 | 97 | 29 | 831.1 h | €335,069 | €76,606 | **+337.4%** | **2.7 mo** |
| **Logistics** | 10 | 114 | 22 | 682.2 h | €252,687 | €72,976 | **+246.3%** | **3.5 mo** |
| **Healthcare** | 10 | 98 | 18 | 356.3 h | €164,034 | €72,314 | **+126.8%** | **5.3 mo** |
| **Retail** | 10 | 104 | 23 | 420.2 h | €129,847 | €75,718 | **+71.5%** | **7.0 mo** |
| **Agri-Food** | 10 | 94 | 15 | 255.0 h | €85,263 | €60,254 | **+41.5%** | **8.5 mo** |
| **Program Total** | **60** | **617** | **143** | **3,476.0 h** | **€1,438,886** | **€450,684** | **+219.3%** | **3.8 mo** |

### 2. Medallion Data-Quality & Lineage Audit (`mart_data_quality_lineage`)

| Entity | Bronze Raw Rows | Silver Clean Rows | Duplicates Removed (`ROW_NUMBER`) | Quarantined Rows |
| :--- | :---: | :---: | :---: | :---: |
| `companies` | 64 | 60 | 2 | 2 |
| `learners` | 1,089 | 1,080 | 4 | 5 |
| `module_events` | 4,527 | 4,492 | 30 | 5 |
| `automation_deployments` | 150 | 143 | 4 | 3 |
| **Total** | **5,830** | **5,775** | **40** | **15** |

All **8/8 automated SQL quality tests** in [`sql/05_quality_tests.sql`](sql/05_quality_tests.sql) (primary-key uniqueness, composite `(learner_id, module_id)` grain uniqueness, foreign-key integrity across dimensions and facts, score bounds `[0, 100]`, and strictly positive ROI savings) pass with **0 failing rows**.

---

## Key Analytics Engineering Decisions

1. **SQL-first Medallion separation:** Transformations live in versioned standalone SQL scripts (`sql/01`–`sql/05`) rather than buried inside Python loops, keeping lineage transparent and easy to port to DuckDB, PostgreSQL, BigQuery, or dbt.
2. **Window-function deduplication + explicit quarantine:** Duplicate LMS sync records are resolved deterministically via `ROW_NUMBER() OVER (PARTITION BY learner_id, module_id ORDER BY completed_date DESC, raw_row_id DESC) = 1`, while corrupt rows (`ORPHAN_COMPANY_FK`, `SCORE_OUT_OF_RANGE`, `INVALID_HOURS_SAVED`, malformed dates) are routed to `silver_quarantine` instead of silently dropped.
3. **Kimball Star Schema with enforced keys:** Separating `dim_company`, `dim_learner`, and `dim_module` from `fact_module_completions` and `fact_automation_roi` enables clean slice-and-dice BI consumption in Power BI, Looker Studio, or Excel Power Pivot.
4. **Fail-fast SQL quality gate & idempotency:** Re-running the full pipeline produces byte-equivalent KPIs and row counts (`test_pipeline_is_strictly_idempotent_across_reruns`), and any SQL assertion returning `> 0` failing rows halts BI mart publication.

---

## Project Structure

```text
sme-training-roi-warehouse/
├── assets/
│   └── warehouse_roi_overview.png   # 4-panel executive BI dashboard
├── sql/
│   ├── 01_bronze_schema.sql         # Raw landing tables
│   ├── 02_silver_transform.sql      # Canonicalization, ROW_NUMBER dedup & quarantine
│   ├── 03_gold_star_schema.sql      # Kimball dim_* and fact_* tables with FKs
│   ├── 04_gold_kpi_marts.sql        # BI analytical views (funnel, cohorts, ROI, lineage)
│   └── 05_quality_tests.sql         # 8 automated dbt-style SQL assertions
├── src/sme_roi_warehouse/
│   ├── generator.py                 # Deterministic messy raw CSV export generator
│   ├── pipeline.py                  # Medallion runner, SQL quality gate & CSV mart exporter
│   ├── plotting.py                  # Matplotlib executive dashboard renderer
│   └── cli.py                       # Single-command `build` CLI
└── tests/
    └── test_warehouse.py            # Quality gate, idempotency & quarantine tests
```

## Author

**Alejandro Montejo de Luna**

## License

MIT — see [LICENSE](LICENSE).
