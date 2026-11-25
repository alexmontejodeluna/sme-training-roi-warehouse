-- 01_bronze_schema.sql
-- Raw landing layer preserving messy CSV exports verbatim for full auditability.

DROP TABLE IF EXISTS bronze_companies;
DROP TABLE IF EXISTS bronze_learners;
DROP TABLE IF EXISTS bronze_module_events;
DROP TABLE IF EXISTS bronze_automation_deployments;

CREATE TABLE bronze_companies (
    raw_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id TEXT,
    company_name TEXT,
    sector_raw TEXT,
    size_band TEXT,
    program_cost_eur REAL,
    hourly_labor_cost_eur REAL
);

CREATE TABLE bronze_learners (
    raw_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id TEXT,
    company_id TEXT,
    cohort_id TEXT,
    role_level TEXT,
    enrolled_at TEXT
);

CREATE TABLE bronze_module_events (
    raw_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT,
    learner_id TEXT,
    module_id TEXT,
    module_order INTEGER,
    module_name TEXT,
    score_pct REAL,
    study_hours REAL,
    completed_at TEXT
);

CREATE TABLE bronze_automation_deployments (
    raw_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    deployment_id TEXT,
    company_id TEXT,
    lead_learner_id TEXT,
    tool_stack TEXT,
    use_case TEXT,
    monthly_hours_saved REAL,
    implementation_cost_eur REAL,
    deployed_at TEXT
);
