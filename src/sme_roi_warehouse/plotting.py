"""Publication-grade 4-panel executive BI visual rendered from Gold warehouse marts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


def render_warehouse_dashboard(summary: dict[str, Any], output_path: Path) -> Path:
    """Render a 4-panel executive dashboard directly from Gold SQL mart results."""
    funnel = summary["curriculum_funnel"]
    cohorts = summary["cohort_performance"]
    sector_roi = summary["sector_roi"]
    lineage = summary["data_quality_lineage"]
    kpis = summary["headline_kpis"]
    q_tests = summary["sql_quality_tests"]

    fig, axes = plt.subplots(2, 2, figsize=(13.8, 8.4), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    # Panel 1 (Top-Left): Curriculum Completion Funnel
    ax1 = axes[0, 0]
    ax1.set_facecolor("#F8FAFC")
    stage_labels = [
        "Enrolled",
        "M1: Strategy",
        "M2: AI & ML",
        "M3: Automation",
        "M4: Data KPIs",
        "M5: Capstone",
    ]
    counts = [int(r["learner_count"]) for r in funnel]
    retentions = [float(r["retention_pct"]) for r in funnel]
    y_pos = np.arange(len(stage_labels))
    colors = ["#1E3A8A", "#1D4ED8", "#2563EB", "#0284C7", "#0D9488", "#059669"]

    bars = ax1.barh(y_pos, counts, color=colors, alpha=0.90, height=0.60)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(stage_labels, fontsize=8.8, color="#1E293B")
    ax1.invert_yaxis()
    ax1.set_xlim(0, max(counts) * 1.36)
    ax1.set_xlabel("Active / Certified SME Learners", fontsize=9.2, color="#334155")
    for bar, cnt, ret in zip(bars, counts, retentions):
        ax1.text(
            cnt + 14,
            bar.get_y() + bar.get_height() / 2,
            f"{cnt:,} ({ret:.1f}%)",
            va="center",
            fontsize=8.3,
            fontweight="bold",
            color="#0F172A",
        )
    ax1.set_title(
        "1. Gold Mart: Curriculum Completion Funnel (1,080 Learners)",
        fontsize=10.6,
        fontweight="bold",
        color="#0F172A",
        loc="left",
        pad=8,
    )
    ax1.grid(True, axis="x", linestyle="--", alpha=0.35, color="#94A3B8")

    # Panel 2 (Top-Right): Annualized AI Automation ROI (%) & Payback Months by Sector
    ax2 = axes[0, 1]
    ax2.set_facecolor("#F8FAFC")
    sectors = [r["sector"] for r in sector_roi]
    rois = [float(r["roi_year1_pct"]) for r in sector_roi]
    paybacks = [float(r["payback_months"]) for r in sector_roi]
    sy = np.arange(len(sectors))
    roi_colors = ["#16A34A" if v >= 100 else "#0284C7" if v >= 40 else "#D97706" for v in rois]

    rbars = ax2.barh(sy, rois, color=roi_colors, alpha=0.90, height=0.58)
    ax2.set_yticks(sy)
    ax2.set_yticklabels(sectors, fontsize=8.8, color="#1E293B")
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(rois) * 1.56)
    ax2.set_xlabel("Year-1 Net ROI (%)", fontsize=9.2, color="#334155")
    for bar, roi_v, pb in zip(rbars, rois, paybacks):
        ax2.text(
            roi_v + max(rois) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"+{roi_v:.0f}% ({pb:.1f} mo payback)",
            va="center",
            fontsize=8.1,
            fontweight="bold",
            color="#0F172A",
        )
    ax2.set_title(
        "2. Gold Mart: Year-1 AI Automation ROI & Payback by SME Sector",
        fontsize=10.6,
        fontweight="bold",
        color="#0F172A",
        loc="left",
        pad=8,
    )
    ax2.grid(True, axis="x", linestyle="--", alpha=0.35, color="#94A3B8")

    # Panel 3 (Bottom-Left): Cohort Certification Rate & Avg Assessment Score
    ax3 = axes[1, 0]
    ax3.set_facecolor("#F8FAFC")
    c_labels = [r["cohort_id"] for r in cohorts]
    cert_rates = [float(r["certification_rate_pct"]) for r in cohorts]
    avg_scores = [float(r["avg_exam_score_pct"]) for r in cohorts]
    cx = np.arange(len(c_labels))
    cw = 0.36

    cb1 = ax3.bar(cx - cw / 2, cert_rates, cw, label="Certification Rate (%)", color="#2563EB", alpha=0.90)
    cb2 = ax3.bar(cx + cw / 2, avg_scores, cw, label="Avg Assessment Score (%)", color="#0D9488", alpha=0.90)
    for bars in (cb1, cb2):
        for bar in bars:
            h = bar.get_height()
            ax3.text(
                bar.get_x() + bar.get_width() / 2,
                h + 1.4,
                f"{h:.0f}%",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color="#0F172A",
            )
    ax3.set_xticks(cx)
    ax3.set_xticklabels(c_labels, fontsize=9.0, color="#1E293B")
    ax3.set_ylim(0, 118)
    ax3.set_yticks([0, 20, 40, 60, 80, 100])
    ax3.set_ylabel("Percentage (%)", fontsize=9.2, color="#334155")
    ax3.set_title(
        "3. Gold Mart: Certification Rate & Exam Score Across Cohorts",
        fontsize=10.6,
        fontweight="bold",
        color="#0F172A",
        loc="left",
        pad=8,
    )
    ax3.grid(True, axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax3.legend(loc="upper center", frameon=True, facecolor="#FFFFFF", fontsize=8.0, ncol=2)

    # Panel 4 (Bottom-Right): Medallion Data-Quality Audit (Duplicates & Quarantined by Table)
    ax4 = axes[1, 1]
    ax4.set_facecolor("#F8FAFC")
    entities = [r["entity"].replace("_", "\n").title() for r in lineage]
    dups = [int(r["duplicates_removed"]) for r in lineage]
    quars = [int(r["quarantined_rows"]) for r in lineage]
    ex = np.arange(len(entities))
    ew = 0.35

    db1 = ax4.bar(ex - ew / 2, dups, ew, label="Duplicates Removed (ROW_NUMBER)", color="#D97706", alpha=0.90)
    db2 = ax4.bar(ex + ew / 2, quars, ew, label="Quarantined Contract Violations", color="#DC2626", alpha=0.88)
    max_dq = max(dups + quars + [1])
    for bars in (db1, db2):
        for bar in bars:
            h = bar.get_height()
            ax4.text(
                bar.get_x() + bar.get_width() / 2,
                h + max_dq * 0.03,
                str(int(h)),
                ha="center",
                va="bottom",
                fontsize=8.2,
                fontweight="bold",
                color="#0F172A",
            )
    ax4.set_xticks(ex)
    ax4.set_xticklabels(entities, fontsize=8.4, color="#1E293B")
    ax4.set_ylim(0, max_dq * 1.32)
    ax4.set_ylabel("Rows Intercepted in Silver Layer", fontsize=9.2, color="#334155")
    ax4.set_title(
        f"4. Silver Quality Gate: Deduplication & Quarantine ({q_tests['passed']}/{q_tests['total_checks']} SQL Tests Passed)",
        fontsize=10.3,
        fontweight="bold",
        color="#0F172A",
        loc="left",
        pad=8,
    )
    ax4.grid(True, axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax4.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", fontsize=7.8)

    fig.suptitle(
        "SME Training & AI ROI Warehouse — Medallion SQL Star Schema, Quality Gate & Executive BI Marts",
        fontsize=13.2,
        fontweight="bold",
        color="#0F172A",
        y=0.985,
    )
    fig.text(
        0.5,
        0.946,
        f"{kpis['total_smes']} SMEs  |  {kpis['total_learners']:,} Learners  |  "
        f"{kpis['total_automations']} Deployed Workflows ({kpis['total_monthly_hours_saved']:,.0f} hrs/mo saved)  |  "
        f"Year-1 ROI: +{kpis['overall_year1_roi_pct']:.1f}% ({kpis['overall_payback_months']:.1f} mo payback)",
        ha="center",
        fontsize=9.1,
        color="#475569",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
    fig.savefig(output_path, dpi=180, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)
    return output_path
