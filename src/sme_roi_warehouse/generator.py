"""Deterministic generator for messy raw SME AI training & automation ROI CSV exports."""

from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path
import random

SECTORS = [
    # canonical, messy variants, hourly_labor_eur, auto_adoption_prob, hours_saved_range
    ("Manufacturing", ["Manufacturing", "manufacturing ", "MANUFACTURING"], 34.0, 0.34, (16.0, 38.0)),
    ("Logistics", ["Logistics", "logistics", "  Logistics  "], 31.0, 0.38, (18.0, 42.0)),
    ("Professional Services", ["Professional Services", "professional services", "PROFESSIONAL SERVICES"], 42.0, 0.42, (15.0, 36.0)),
    ("Healthcare", ["Healthcare", "healthcare ", "HEALTHCARE"], 38.0, 0.26, (12.0, 28.0)),
    ("Retail", ["Retail", "retail", "RETAIL "], 26.0, 0.28, (10.0, 26.0)),
    ("Agri-Food", ["Agri-Food", "agri-food", "AGRI-FOOD "], 28.0, 0.24, (11.0, 25.0)),
]

MODULES = [
    ("MOD-01", 1, "Digital Transformation Strategy", 0.94),
    ("MOD-02", 2, "AI & Machine Learning Fundamentals", 0.86),
    ("MOD-03", 3, "Intelligent Process Automation", 0.78),
    ("MOD-04", 4, "Data-Driven KPIs & BI", 0.73),
    ("MOD-05", 5, "Applied AI Capstone & ROI", 0.67),
]

TOOL_STACKS = ["n8n + Python", "Power Automate + Excel", "Python + Local LLM", "Make + SQL"]
USE_CASES = [
    "Invoice OCR & ERP Reconciliation",
    "Automated Customer Ticket Triage",
    "Weekly KPI Reporting Pipeline",
    "Inventory Reorder Forecasting",
    "Compliance Document Checklist QA",
]
ROLE_LEVELS = ["Operations", "Analyst", "Team Lead", "Manager", "IT / Technical"]
SIZE_BANDS = ["Micro (1-9)", "Small (10-49)", "Medium (50-249)"]


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate_raw_csvs(raw_dir: Path, seed: int = 42) -> dict[str, Path]:
    """Generate 4 deterministic raw CSV exports with realistic duplicates & data defects."""
    rng = random.Random(seed)
    raw_dir.mkdir(parents=True, exist_ok=True)

    # 1. Companies (60 valid SMEs + 2 exact duplicates + 2 invalid cost rows)
    companies: list[dict] = []
    company_meta: list[dict] = []
    cid = 1
    for canonical, variants, labor_cost, adoption_p, hrs_range in SECTORS:
        for i in range(10):
            comp_id = f"SME-{cid:03d}"
            size = rng.choice(SIZE_BANDS)
            prog_cost = round(rng.uniform(3200.0, 5600.0), 2)
            row = {
                "company_id": comp_id,
                "company_name": f"{canonical.split()[0]} Partners {cid:02d}",
                "sector_raw": rng.choice(variants),
                "size_band": size,
                "program_cost_eur": prog_cost,
                "hourly_labor_cost_eur": round(labor_cost * rng.uniform(0.92, 1.08), 2),
            }
            companies.append(row)
            company_meta.append(
                {
                    **row,
                    "sector": canonical,
                    "adoption_p": adoption_p,
                    "hrs_range": hrs_range,
                }
            )
            cid += 1

    # Inject realistic dirty & duplicate company rows
    companies.append(dict(companies[4]))
    companies.append(dict(companies[19]))
    companies.append(
        {
            "company_id": "SME-BAD-01",
            "company_name": "Broken Cost Corp",
            "sector_raw": "retail",
            "size_band": "Small (10-49)",
            "program_cost_eur": -500.0,
            "hourly_labor_cost_eur": 30.0,
        }
    )
    companies.append(
        {
            "company_id": "",
            "company_name": "Missing Key Ltd",
            "sector_raw": "Logistics",
            "size_band": "Micro (1-9)",
            "program_cost_eur": 3000.0,
            "hourly_labor_cost_eur": 29.0,
        }
    )

    # 2. Learners (1,080 valid across 6 cohorts C1-C6 + duplicates + orphans + bad dates)
    learners: list[dict] = []
    valid_learners: list[dict] = []
    cohort_start_dates = {
        f"C{c}": date(2025, 11, 1) + timedelta(days=(c - 1) * 45) for c in range(1, 7)
    }
    # Slight upward cohort maturity curve (later cohorts benefit from refined tutoring/materials)
    cohort_bonus = {"C1": -0.04, "C2": -0.02, "C3": 0.0, "C4": 0.02, "C5": 0.04, "C6": 0.06}

    lid = 1
    for c_idx in range(1, 7):
        cohort_id = f"C{c_idx}"
        base_dt = cohort_start_dates[cohort_id]
        for _ in range(180):
            comp = rng.choice(company_meta)
            learner_id = f"LRN-{lid:04d}"
            enrolled_dt = base_dt + timedelta(days=rng.randint(0, 6))
            row = {
                "learner_id": learner_id,
                "company_id": comp["company_id"],
                "cohort_id": cohort_id if lid % 9 != 0 else f" {cohort_id.lower()} ",
                "role_level": rng.choice(ROLE_LEVELS),
                "enrolled_at": enrolled_dt.isoformat(),
            }
            learners.append(row)
            valid_learners.append({**row, "cohort_clean": cohort_id, "company": comp, "enrolled_dt": enrolled_dt})
            lid += 1

    # Inject duplicate, orphan FK, and malformed date learners
    for dup_idx in (10, 120, 450, 777):
        learners.append(dict(learners[dup_idx]))
    for i in range(4):
        learners.append(
            {
                "learner_id": f"LRN-ORPH-{i+1}",
                "company_id": "SME-999-UNKNOWN",
                "cohort_id": "C3",
                "role_level": "Analyst",
                "enrolled_at": "2026-02-01",
            }
        )
    learners.append(
        {
            "learner_id": "LRN-BADDATE-1",
            "company_id": "SME-001",
            "cohort_id": "C2",
            "role_level": "Operations",
            "enrolled_at": "01/02/2026",
        }
    )

    # 3. Module completion events (sequential funnel + realistic drop-off + duplicates + dirty rows)
    module_events: list[dict] = []
    certified_by_company: dict[str, list[str]] = {}
    eid = 1

    for lrn in valid_learners:
        bonus = cohort_bonus[lrn["cohort_clean"]]
        prev_completed = True
        passed_all = True
        curr_dt = lrn["enrolled_dt"]

        for mod_id, mod_order, mod_name, base_prob in MODULES:
            if not prev_completed:
                passed_all = False
                break
            # Sequential step probability scaled so cumulative retention stays realistic
            step_prob = min(0.98, max(0.55, (base_prob if mod_order == 1 else (base_prob / MODULES[mod_order - 2][3])) + bonus * 0.35))
            if rng.random() > step_prob:
                prev_completed = False
                passed_all = False
                break

            curr_dt = curr_dt + timedelta(days=rng.randint(5, 11))
            score = round(min(100.0, max(58.0, rng.gauss(82.5 + bonus * 35.0, 7.5))), 2)
            if score < 70.0:
                passed_all = False
            study_hrs = round(max(4.0, rng.gauss(34.0, 5.5)), 2)

            ev = {
                "event_id": f"EVT-{eid:06d}",
                "learner_id": lrn["learner_id"],
                "module_id": mod_id,
                "module_order": mod_order,
                "module_name": mod_name,
                "score_pct": score,
                "study_hours": study_hrs,
                "completed_at": curr_dt.isoformat(),
            }
            module_events.append(ev)
            eid += 1

        if passed_all:
            certified_by_company.setdefault(lrn["company"]["company_id"], []).append(lrn["learner_id"])

    # Inject duplicate module completion logs (e.g. Moodle re-sync exporting same learner/module twice)
    for dup_i in range(0, 60, 2):
        dup = dict(module_events[dup_i * 15])
        dup["event_id"] = f"EVT-DUP-{dup_i:03d}"
        module_events.append(dup)

    # Inject dirty module events (score > 100, negative hours, orphan learner, bad date)
    dirty_events = [
        {"event_id": "EVT-BAD-01", "learner_id": "LRN-0005", "module_id": "MOD-01", "module_order": 1, "module_name": "Digital Transformation Strategy", "score_pct": 115.0, "study_hours": 30.0, "completed_at": "2026-01-15"},
        {"event_id": "EVT-BAD-02", "learner_id": "LRN-0010", "module_id": "MOD-02", "module_order": 2, "module_name": "AI & Machine Learning Fundamentals", "score_pct": -5.0, "study_hours": 28.0, "completed_at": "2026-01-20"},
        {"event_id": "EVT-BAD-03", "learner_id": "LRN-0012", "module_id": "MOD-03", "module_order": 3, "module_name": "Intelligent Process Automation", "score_pct": 85.0, "study_hours": -4.0, "completed_at": "2026-02-01"},
        {"event_id": "EVT-BAD-04", "learner_id": "LRN-GHOST-999", "module_id": "MOD-01", "module_order": 1, "module_name": "Digital Transformation Strategy", "score_pct": 88.0, "study_hours": 32.0, "completed_at": "2026-01-12"},
        {"event_id": "EVT-BAD-05", "learner_id": "LRN-0020", "module_id": "MOD-02", "module_order": 2, "module_name": "AI & Machine Learning Fundamentals", "score_pct": 81.0, "study_hours": 31.0, "completed_at": "bad-date"},
    ]
    module_events.extend(dirty_events)

    # 4. Post-training AI Automation Deployments (ROI tracking)
    deployments: list[dict] = []
    did = 1
    for comp in company_meta:
        certs = certified_by_company.get(comp["company_id"], [])
        if not certs:
            continue
        # Each company with certified staff deploys 1-4 workflows depending on sector adoption rate
        n_candidates = min(len(certs), 7)
        for lead_lrn in rng.sample(certs, n_candidates):
            if rng.random() <= comp["adoption_p"]:
                hrs = round(rng.uniform(*comp["hrs_range"]), 2)
                impl_cost = round(rng.uniform(450.0, 2100.0), 2)
                dep_dt = date(2026, 4, 1) + timedelta(days=rng.randint(0, 150))
                deployments.append(
                    {
                        "deployment_id": f"AUTO-{did:04d}",
                        "company_id": comp["company_id"],
                        "lead_learner_id": lead_lrn,
                        "tool_stack": rng.choice(TOOL_STACKS),
                        "use_case": rng.choice(USE_CASES),
                        "monthly_hours_saved": hrs,
                        "implementation_cost_eur": impl_cost,
                        "deployed_at": dep_dt.isoformat(),
                    }
                )
                did += 1

    # Inject duplicate & dirty automation records
    for dup_i in (0, 5, 15, 25):
        if dup_i < len(deployments):
            deployments.append(dict(deployments[dup_i]))
    deployments.extend(
        [
            {"deployment_id": "AUTO-BAD-01", "company_id": "SME-001", "lead_learner_id": "LRN-0001", "tool_stack": "n8n + Python", "use_case": "Invalid Negative Hours", "monthly_hours_saved": -12.0, "implementation_cost_eur": 500.0, "deployed_at": "2026-06-01"},
            {"deployment_id": "AUTO-BAD-02", "company_id": "SME-UNKNOWN", "lead_learner_id": "LRN-0001", "tool_stack": "Python + Local LLM", "use_case": "Orphan Company", "monthly_hours_saved": 20.0, "implementation_cost_eur": 700.0, "deployed_at": "2026-06-05"},
            {"deployment_id": "AUTO-BAD-03", "company_id": "SME-003", "lead_learner_id": "LRN-0002", "tool_stack": "Make + SQL", "use_case": "Negative Impl Cost", "monthly_hours_saved": 15.0, "implementation_cost_eur": -100.0, "deployed_at": "2026-06-08"},
        ]
    )

    paths = {
        "companies": raw_dir / "companies.csv",
        "learners": raw_dir / "learners.csv",
        "module_events": raw_dir / "module_events.csv",
        "automation_deployments": raw_dir / "automation_deployments.csv",
    }
    _write_csv(paths["companies"], list(companies[0].keys()), companies)
    _write_csv(paths["learners"], list(learners[0].keys()), learners)
    _write_csv(paths["module_events"], list(module_events[0].keys()), module_events)
    _write_csv(paths["automation_deployments"], list(deployments[0].keys()), deployments)
    return paths
