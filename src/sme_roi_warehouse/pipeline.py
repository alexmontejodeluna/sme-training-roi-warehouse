"""Medallion SQL pipeline runner, automated SQL quality gate, and BI mart exporter."""

from __future__ import annotations

import csv
from pathlib import Path
import sqlite3
from typing import Any

from .generator import generate_raw_csvs

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"


def _load_csv_into_table(
    conn: sqlite3.Connection,
    csv_path: Path,
    table_name: str,
    columns: list[str],
    float_cols: set[str] | None = None,
    int_cols: set[str] | None = None,
) -> int:
    float_cols = float_cols or set()
    int_cols = int_cols or set()
    placeholders = ", ".join("?" for _ in columns)
    col_list = ", ".join(columns)
    rows_to_insert: list[tuple[Any, ...]] = []

    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        for raw in csv.DictReader(fh):
            vals: list[Any] = []
            for col in columns:
                v = raw.get(col)
                if v is None or v == "":
                    vals.append(None)
                elif col in float_cols:
                    vals.append(float(v))
                elif col in int_cols:
                    vals.append(int(v))
                else:
                    vals.append(v)
            rows_to_insert.append(tuple(vals))

    conn.executemany(
        f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})",
        rows_to_insert,
    )
    return len(rows_to_insert)


def _fetch_all_dicts(conn: sqlite3.Connection, query: str) -> list[dict[str, Any]]:
    cur = conn.execute(query)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def _export_view_to_csv(conn: sqlite3.Connection, view_name: str, out_path: Path) -> list[dict[str, Any]]:
    rows = _fetch_all_dicts(conn, f"SELECT * FROM {view_name}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        with out_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    return rows


def build_warehouse(
    db_path: Path,
    raw_dir: Path,
    bi_export_dir: Path,
    sql_dir: Path = SQL_DIR,
    seed: int = 42,
) -> dict[str, Any]:
    """Execute the full idempotent Bronze -> Silver -> Gold SQL warehouse build."""
    raw_paths = generate_raw_csvs(raw_dir=raw_dir, seed=seed)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        # 1. Bronze landing schema + raw CSV ingestion
        conn.executescript((sql_dir / "01_bronze_schema.sql").read_text(encoding="utf-8"))
        bronze_counts = {
            "companies": _load_csv_into_table(
                conn,
                raw_paths["companies"],
                "bronze_companies",
                ["company_id", "company_name", "sector_raw", "size_band", "program_cost_eur", "hourly_labor_cost_eur"],
                float_cols={"program_cost_eur", "hourly_labor_cost_eur"},
            ),
            "learners": _load_csv_into_table(
                conn,
                raw_paths["learners"],
                "bronze_learners",
                ["learner_id", "company_id", "cohort_id", "role_level", "enrolled_at"],
            ),
            "module_events": _load_csv_into_table(
                conn,
                raw_paths["module_events"],
                "bronze_module_events",
                ["event_id", "learner_id", "module_id", "module_order", "module_name", "score_pct", "study_hours", "completed_at"],
                float_cols={"score_pct", "study_hours"},
                int_cols={"module_order"},
            ),
            "automation_deployments": _load_csv_into_table(
                conn,
                raw_paths["automation_deployments"],
                "bronze_automation_deployments",
                ["deployment_id", "company_id", "lead_learner_id", "tool_stack", "use_case", "monthly_hours_saved", "implementation_cost_eur", "deployed_at"],
                float_cols={"monthly_hours_saved", "implementation_cost_eur"},
            ),
        }

        # 2. Silver cleansing, deduplication & quarantine
        conn.executescript((sql_dir / "02_silver_transform.sql").read_text(encoding="utf-8"))

        # 3. Gold Kimball Star Schema
        conn.executescript((sql_dir / "03_gold_star_schema.sql").read_text(encoding="utf-8"))

        # 4. Gold BI analytical marts
        conn.executescript((sql_dir / "04_gold_kpi_marts.sql").read_text(encoding="utf-8"))
        conn.commit()

        # 5. Automated SQL quality tests gate
        test_sql = (sql_dir / "05_quality_tests.sql").read_text(encoding="utf-8")
        quality_tests = _fetch_all_dicts(conn, test_sql)
        failed_tests = [t for t in quality_tests if int(t["failing_rows"]) > 0]
        if failed_tests:
            raise RuntimeError(f"SQL data-quality gate failed: {failed_tests}")

        # 6. Export BI-ready Gold marts to CSV
        funnel = _export_view_to_csv(conn, "mart_curriculum_funnel", bi_export_dir / "mart_curriculum_funnel.csv")
        cohorts = _export_view_to_csv(conn, "mart_cohort_performance", bi_export_dir / "mart_cohort_performance.csv")
        sector_roi = _export_view_to_csv(conn, "mart_sector_roi", bi_export_dir / "mart_sector_roi.csv")
        lineage = _export_view_to_csv(conn, "mart_data_quality_lineage", bi_export_dir / "mart_data_quality_lineage.csv")

        quarantine_rules = _fetch_all_dicts(
            conn,
            "SELECT rule_name, COUNT(*) AS count FROM silver_quarantine GROUP BY rule_name ORDER BY count DESC, rule_name ASC",
        )

        # Executive headline rollups
        totals = _fetch_all_dicts(
            conn,
            """
            SELECT
                (SELECT COUNT(*) FROM dim_company) AS total_smes,
                (SELECT COUNT(*) FROM dim_learner) AS total_learners,
                (SELECT COUNT(*) FROM fact_module_completions) AS total_completions,
                (SELECT COUNT(*) FROM fact_automation_roi) AS total_automations,
                ROUND((SELECT SUM(monthly_hours_saved) FROM fact_automation_roi), 1) AS total_monthly_hours_saved,
                ROUND((SELECT SUM(annual_labor_savings_eur) FROM fact_automation_roi), 2) AS total_annual_savings_eur,
                ROUND((SELECT SUM(program_cost_eur) FROM dim_company) + (SELECT SUM(implementation_cost_eur) FROM fact_automation_roi), 2) AS total_investment_eur
            """,
        )[0]
        totals["overall_year1_roi_pct"] = round(
            100.0
            * (totals["total_annual_savings_eur"] - totals["total_investment_eur"])
            / totals["total_investment_eur"],
            1,
        )
        totals["overall_payback_months"] = round(
            totals["total_investment_eur"] / (totals["total_annual_savings_eur"] / 12.0),
            1,
        )

        return {
            "bronze_ingested": bronze_counts,
            "headline_kpis": totals,
            "sql_quality_tests": {
                "total_checks": len(quality_tests),
                "passed": len(quality_tests) - len(failed_tests),
                "failed": len(failed_tests),
                "checks": quality_tests,
            },
            "curriculum_funnel": funnel,
            "cohort_performance": cohorts,
            "sector_roi": sector_roi,
            "data_quality_lineage": lineage,
            "quarantine_by_rule": quarantine_rules,
        }
    finally:
        conn.close()
