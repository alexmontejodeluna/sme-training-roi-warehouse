"""Automated tests for Medallion SQL transformations, quality gate, idempotency, and BI exports."""

from __future__ import annotations

from pathlib import Path
import sqlite3

from sme_roi_warehouse.pipeline import build_warehouse


def test_medallion_build_passes_all_sql_quality_tests_and_exports_marts(tmp_path: Path) -> None:
    db_path = tmp_path / "wh.db"
    raw_dir = tmp_path / "raw"
    bi_dir = tmp_path / "bi"

    summary = build_warehouse(db_path=db_path, raw_dir=raw_dir, bi_export_dir=bi_dir)

    assert summary["sql_quality_tests"]["total_checks"] == 8
    assert summary["sql_quality_tests"]["passed"] == 8
    assert summary["sql_quality_tests"]["failed"] == 0

    kpis = summary["headline_kpis"]
    assert kpis["total_smes"] == 60
    assert kpis["total_learners"] == 1080
    assert kpis["total_automations"] > 50
    assert kpis["overall_year1_roi_pct"] > 0

    # Verify all 4 BI mart CSV exports exist and are non-empty
    for fname in (
        "mart_curriculum_funnel.csv",
        "mart_cohort_performance.csv",
        "mart_sector_roi.csv",
        "mart_data_quality_lineage.csv",
    ):
        f = bi_dir / fname
        assert f.exists() and f.stat().st_size > 100


def test_pipeline_is_strictly_idempotent_across_reruns(tmp_path: Path) -> None:
    db_path = tmp_path / "idem.db"
    raw_dir = tmp_path / "raw"
    bi_dir = tmp_path / "bi"

    first = build_warehouse(db_path=db_path, raw_dir=raw_dir, bi_export_dir=bi_dir)
    second = build_warehouse(db_path=db_path, raw_dir=raw_dir, bi_export_dir=bi_dir)

    assert first["headline_kpis"] == second["headline_kpis"]
    assert first["data_quality_lineage"] == second["data_quality_lineage"]


def test_quarantine_isolates_corrupt_rows_and_canonicalizes_sectors(tmp_path: Path) -> None:
    db_path = tmp_path / "quar.db"
    build_warehouse(db_path=db_path, raw_dir=tmp_path / "raw", bi_export_dir=tmp_path / "bi")

    conn = sqlite3.connect(str(db_path))
    try:
        sectors = {row[0] for row in conn.execute("SELECT DISTINCT sector FROM dim_company")}
        assert sectors == {
            "Manufacturing",
            "Logistics",
            "Professional Services",
            "Healthcare",
            "Retail",
            "Agri-Food",
        }

        q_count = conn.execute("SELECT COUNT(*) FROM silver_quarantine").fetchone()[0]
        assert q_count == 15

        bad_scores = conn.execute(
            "SELECT COUNT(*) FROM fact_module_completions WHERE score_pct < 0 OR score_pct > 100"
        ).fetchone()[0]
        assert bad_scores == 0
    finally:
        conn.close()
