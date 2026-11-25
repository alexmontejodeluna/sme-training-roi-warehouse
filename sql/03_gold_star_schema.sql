-- 03_gold_star_schema.sql
-- Kimball Star Schema (Dimensions + Facts) with enforced relational keys.

PRAGMA foreign_keys = OFF;
DROP TABLE IF EXISTS fact_automation_roi;
DROP TABLE IF EXISTS fact_module_completions;
DROP TABLE IF EXISTS dim_module;
DROP TABLE IF EXISTS dim_learner;
DROP TABLE IF EXISTS dim_company;
PRAGMA foreign_keys = ON;

CREATE TABLE dim_company (
    company_id TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    sector TEXT NOT NULL,
    size_band TEXT NOT NULL,
    program_cost_eur REAL NOT NULL,
    hourly_labor_cost_eur REAL NOT NULL
);

INSERT INTO dim_company
SELECT company_id, company_name, sector, size_band, program_cost_eur, hourly_labor_cost_eur
FROM silver_companies;

CREATE TABLE dim_learner (
    learner_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES dim_company(company_id),
    cohort_id TEXT NOT NULL,
    role_level TEXT NOT NULL,
    enrolled_date TEXT NOT NULL
);

INSERT INTO dim_learner
SELECT learner_id, company_id, cohort_id, role_level, enrolled_date
FROM silver_learners;

CREATE TABLE dim_module (
    module_id TEXT PRIMARY KEY,
    module_order INTEGER NOT NULL UNIQUE,
    module_name TEXT NOT NULL
);

INSERT INTO dim_module (module_id, module_order, module_name)
SELECT DISTINCT module_id, module_order, module_name
FROM silver_module_events
ORDER BY module_order ASC;

CREATE TABLE fact_module_completions (
    completion_key INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id TEXT NOT NULL REFERENCES dim_learner(learner_id),
    company_id TEXT NOT NULL REFERENCES dim_company(company_id),
    module_id TEXT NOT NULL REFERENCES dim_module(module_id),
    cohort_id TEXT NOT NULL,
    score_pct REAL NOT NULL,
    study_hours REAL NOT NULL,
    passed_flag INTEGER NOT NULL CHECK (passed_flag IN (0, 1)),
    completed_date TEXT NOT NULL,
    UNIQUE (learner_id, module_id)
);

INSERT INTO fact_module_completions (
    learner_id, company_id, module_id, cohort_id, score_pct, study_hours, passed_flag, completed_date
)
SELECT
    e.learner_id,
    l.company_id,
    e.module_id,
    l.cohort_id,
    e.score_pct,
    e.study_hours,
    CASE WHEN e.score_pct >= 70.0 THEN 1 ELSE 0 END AS passed_flag,
    e.completed_date
FROM silver_module_events e
INNER JOIN dim_learner l ON e.learner_id = l.learner_id;

CREATE TABLE fact_automation_roi (
    deployment_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES dim_company(company_id),
    lead_learner_id TEXT NOT NULL REFERENCES dim_learner(learner_id),
    tool_stack TEXT NOT NULL,
    use_case TEXT NOT NULL,
    monthly_hours_saved REAL NOT NULL,
    annual_hours_saved REAL NOT NULL,
    annual_labor_savings_eur REAL NOT NULL,
    implementation_cost_eur REAL NOT NULL,
    net_first_year_value_eur REAL NOT NULL,
    deployed_date TEXT NOT NULL
);

INSERT INTO fact_automation_roi
SELECT
    a.deployment_id,
    a.company_id,
    a.lead_learner_id,
    a.tool_stack,
    a.use_case,
    a.monthly_hours_saved,
    ROUND(a.monthly_hours_saved * 12.0, 2) AS annual_hours_saved,
    ROUND(a.monthly_hours_saved * 12.0 * c.hourly_labor_cost_eur, 2) AS annual_labor_savings_eur,
    a.implementation_cost_eur,
    ROUND((a.monthly_hours_saved * 12.0 * c.hourly_labor_cost_eur) - a.implementation_cost_eur, 2) AS net_first_year_value_eur,
    a.deployed_date
FROM silver_automation_deployments a
INNER JOIN dim_company c ON a.company_id = c.company_id;
