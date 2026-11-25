-- 02_silver_transform.sql
-- Cleansed, deduplicated, canonicalized Silver layer + explicit quarantine routing.

DROP TABLE IF EXISTS silver_quarantine;
DROP TABLE IF EXISTS silver_companies;
DROP TABLE IF EXISTS silver_learners;
DROP TABLE IF EXISTS silver_module_events;
DROP TABLE IF EXISTS silver_automation_deployments;

CREATE TABLE silver_quarantine (
    quarantine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_table TEXT NOT NULL,
    source_row_id INTEGER NOT NULL,
    rule_name TEXT NOT NULL,
    record_key TEXT,
    detail TEXT NOT NULL
);

-- 1. Silver Companies: normalize sector casing/whitespace, validate positive costs
INSERT INTO silver_quarantine (source_table, source_row_id, rule_name, record_key, detail)
SELECT
    'bronze_companies',
    raw_row_id,
    CASE
        WHEN TRIM(COALESCE(company_id, '')) = '' THEN 'MISSING_COMPANY_ID'
        WHEN program_cost_eur IS NULL OR program_cost_eur <= 0 THEN 'INVALID_PROGRAM_COST'
        WHEN hourly_labor_cost_eur IS NULL OR hourly_labor_cost_eur <= 0 THEN 'INVALID_LABOR_COST'
        ELSE 'UNKNOWN_ERROR'
    END,
    company_id,
    'Rejected during Silver company contract validation'
FROM bronze_companies
WHERE TRIM(COALESCE(company_id, '')) = ''
   OR program_cost_eur IS NULL OR program_cost_eur <= 0
   OR hourly_labor_cost_eur IS NULL OR hourly_labor_cost_eur <= 0;

CREATE TABLE silver_companies AS
WITH dedup AS (
    SELECT
        TRIM(company_id) AS company_id,
        TRIM(company_name) AS company_name,
        CASE LOWER(TRIM(sector_raw))
            WHEN 'manufacturing' THEN 'Manufacturing'
            WHEN 'logistics' THEN 'Logistics'
            WHEN 'retail' THEN 'Retail'
            WHEN 'healthcare' THEN 'Healthcare'
            WHEN 'professional services' THEN 'Professional Services'
            WHEN 'agri-food' THEN 'Agri-Food'
            ELSE 'Other'
        END AS sector,
        TRIM(size_band) AS size_band,
        ROUND(program_cost_eur, 2) AS program_cost_eur,
        ROUND(hourly_labor_cost_eur, 2) AS hourly_labor_cost_eur,
        ROW_NUMBER() OVER (PARTITION BY TRIM(company_id) ORDER BY raw_row_id DESC) AS rn
    FROM bronze_companies
    WHERE TRIM(COALESCE(company_id, '')) != ''
      AND program_cost_eur > 0
      AND hourly_labor_cost_eur > 0
)
SELECT company_id, company_name, sector, size_band, program_cost_eur, hourly_labor_cost_eur
FROM dedup
WHERE rn = 1;

-- 2. Silver Learners: enforce company referential integrity and valid ISO date
INSERT INTO silver_quarantine (source_table, source_row_id, rule_name, record_key, detail)
SELECT
    'bronze_learners',
    b.raw_row_id,
    CASE
        WHEN TRIM(COALESCE(b.learner_id, '')) = '' THEN 'MISSING_LEARNER_ID'
        WHEN c.company_id IS NULL THEN 'ORPHAN_COMPANY_FK'
        WHEN b.enrolled_at IS NULL OR LENGTH(TRIM(b.enrolled_at)) < 10 OR SUBSTR(TRIM(b.enrolled_at), 5, 1) != '-' THEN 'INVALID_ENROLLED_DATE'
        ELSE 'UNKNOWN_ERROR'
    END,
    b.learner_id,
    'Rejected during Silver learner contract validation'
FROM bronze_learners b
LEFT JOIN silver_companies c ON TRIM(b.company_id) = c.company_id
WHERE TRIM(COALESCE(b.learner_id, '')) = ''
   OR c.company_id IS NULL
   OR b.enrolled_at IS NULL
   OR LENGTH(TRIM(b.enrolled_at)) < 10
   OR SUBSTR(TRIM(b.enrolled_at), 5, 1) != '-';

CREATE TABLE silver_learners AS
WITH dedup AS (
    SELECT
        TRIM(b.learner_id) AS learner_id,
        TRIM(b.company_id) AS company_id,
        UPPER(TRIM(b.cohort_id)) AS cohort_id,
        TRIM(b.role_level) AS role_level,
        SUBSTR(TRIM(b.enrolled_at), 1, 10) AS enrolled_date,
        ROW_NUMBER() OVER (PARTITION BY TRIM(b.learner_id) ORDER BY b.raw_row_id DESC) AS rn
    FROM bronze_learners b
    INNER JOIN silver_companies c ON TRIM(b.company_id) = c.company_id
    WHERE TRIM(COALESCE(b.learner_id, '')) != ''
      AND b.enrolled_at IS NOT NULL
      AND LENGTH(TRIM(b.enrolled_at)) >= 10
      AND SUBSTR(TRIM(b.enrolled_at), 5, 1) = '-'
)
SELECT learner_id, company_id, cohort_id, role_level, enrolled_date
FROM dedup
WHERE rn = 1;

-- 3. Silver Module Completions: quarantine orphan learners / impossible scores / bad dates, then deduplicate (learner_id, module_id)
INSERT INTO silver_quarantine (source_table, source_row_id, rule_name, record_key, detail)
SELECT
    'bronze_module_events',
    b.raw_row_id,
    CASE
        WHEN l.learner_id IS NULL THEN 'ORPHAN_LEARNER_FK'
        WHEN b.score_pct IS NULL OR b.score_pct < 0 OR b.score_pct > 100 THEN 'SCORE_OUT_OF_RANGE'
        WHEN b.study_hours IS NULL OR b.study_hours <= 0 OR b.study_hours > 200 THEN 'INVALID_STUDY_HOURS'
        WHEN b.completed_at IS NULL OR LENGTH(TRIM(b.completed_at)) < 10 OR SUBSTR(TRIM(b.completed_at), 5, 1) != '-' THEN 'INVALID_COMPLETION_DATE'
        ELSE 'UNKNOWN_ERROR'
    END,
    b.event_id,
    'Rejected during Silver module event validation'
FROM bronze_module_events b
LEFT JOIN silver_learners l ON TRIM(b.learner_id) = l.learner_id
WHERE l.learner_id IS NULL
   OR b.score_pct IS NULL OR b.score_pct < 0 OR b.score_pct > 100
   OR b.study_hours IS NULL OR b.study_hours <= 0 OR b.study_hours > 200
   OR b.completed_at IS NULL OR LENGTH(TRIM(b.completed_at)) < 10 OR SUBSTR(TRIM(b.completed_at), 5, 1) != '-';

CREATE TABLE silver_module_events AS
WITH valid_rows AS (
    SELECT
        TRIM(b.event_id) AS event_id,
        TRIM(b.learner_id) AS learner_id,
        UPPER(TRIM(b.module_id)) AS module_id,
        b.module_order,
        TRIM(b.module_name) AS module_name,
        ROUND(b.score_pct, 2) AS score_pct,
        ROUND(b.study_hours, 2) AS study_hours,
        SUBSTR(TRIM(b.completed_at), 1, 10) AS completed_date,
        ROW_NUMBER() OVER (
            PARTITION BY TRIM(b.learner_id), UPPER(TRIM(b.module_id))
            ORDER BY SUBSTR(TRIM(b.completed_at), 1, 10) DESC, b.raw_row_id DESC
        ) AS rn
    FROM bronze_module_events b
    INNER JOIN silver_learners l ON TRIM(b.learner_id) = l.learner_id
    WHERE b.score_pct BETWEEN 0 AND 100
      AND b.study_hours > 0 AND b.study_hours <= 200
      AND b.completed_at IS NOT NULL
      AND LENGTH(TRIM(b.completed_at)) >= 10
      AND SUBSTR(TRIM(b.completed_at), 5, 1) = '-'
)
SELECT event_id, learner_id, module_id, module_order, module_name, score_pct, study_hours, completed_date
FROM valid_rows
WHERE rn = 1;

-- 4. Silver Automation Deployments: enforce company & learner FKs, positive savings, deduplicate by deployment_id
INSERT INTO silver_quarantine (source_table, source_row_id, rule_name, record_key, detail)
SELECT
    'bronze_automation_deployments',
    b.raw_row_id,
    CASE
        WHEN c.company_id IS NULL THEN 'ORPHAN_COMPANY_FK'
        WHEN l.learner_id IS NULL THEN 'ORPHAN_LEARNER_FK'
        WHEN b.monthly_hours_saved IS NULL OR b.monthly_hours_saved <= 0 OR b.monthly_hours_saved > 500 THEN 'INVALID_HOURS_SAVED'
        WHEN b.implementation_cost_eur IS NULL OR b.implementation_cost_eur < 0 THEN 'INVALID_IMPL_COST'
        ELSE 'UNKNOWN_ERROR'
    END,
    b.deployment_id,
    'Rejected during Silver automation ROI validation'
FROM bronze_automation_deployments b
LEFT JOIN silver_companies c ON TRIM(b.company_id) = c.company_id
LEFT JOIN silver_learners l ON TRIM(b.lead_learner_id) = l.learner_id
WHERE c.company_id IS NULL
   OR l.learner_id IS NULL
   OR b.monthly_hours_saved IS NULL OR b.monthly_hours_saved <= 0 OR b.monthly_hours_saved > 500
   OR b.implementation_cost_eur IS NULL OR b.implementation_cost_eur < 0;

CREATE TABLE silver_automation_deployments AS
WITH valid_rows AS (
    SELECT
        TRIM(b.deployment_id) AS deployment_id,
        TRIM(b.company_id) AS company_id,
        TRIM(b.lead_learner_id) AS lead_learner_id,
        TRIM(b.tool_stack) AS tool_stack,
        TRIM(b.use_case) AS use_case,
        ROUND(b.monthly_hours_saved, 2) AS monthly_hours_saved,
        ROUND(b.implementation_cost_eur, 2) AS implementation_cost_eur,
        SUBSTR(TRIM(b.deployed_at), 1, 10) AS deployed_date,
        ROW_NUMBER() OVER (PARTITION BY TRIM(b.deployment_id) ORDER BY b.raw_row_id DESC) AS rn
    FROM bronze_automation_deployments b
    INNER JOIN silver_companies c ON TRIM(b.company_id) = c.company_id
    INNER JOIN silver_learners l ON TRIM(b.lead_learner_id) = l.learner_id
    WHERE b.monthly_hours_saved > 0 AND b.monthly_hours_saved <= 500
      AND b.implementation_cost_eur >= 0
)
SELECT deployment_id, company_id, lead_learner_id, tool_stack, use_case, monthly_hours_saved, implementation_cost_eur, deployed_date
FROM valid_rows
WHERE rn = 1;
