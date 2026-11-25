-- 04_gold_kpi_marts.sql
-- BI-ready analytical marts for Power BI, Looker Studio, and executive reporting.

DROP VIEW IF EXISTS mart_curriculum_funnel;
DROP VIEW IF EXISTS mart_cohort_performance;
DROP VIEW IF EXISTS mart_sector_roi;
DROP VIEW IF EXISTS mart_data_quality_lineage;

-- 1. Overall Curriculum Completion Funnel (Enrolled -> M1 -> M5 Certified)
CREATE VIEW mart_curriculum_funnel AS
WITH total_enrolled AS (
    SELECT COUNT(*) AS enrolled_learners FROM dim_learner
),
module_counts AS (
    SELECT
        m.module_order,
        m.module_id,
        m.module_name,
        COUNT(DISTINCT f.learner_id) AS completed_learners,
        ROUND(AVG(f.score_pct), 2) AS avg_score_pct,
        ROUND(AVG(f.study_hours), 2) AS avg_study_hours
    FROM dim_module m
    LEFT JOIN fact_module_completions f ON m.module_id = f.module_id AND f.passed_flag = 1
    GROUP BY m.module_order, m.module_id, m.module_name
)
SELECT
    0 AS stage_order,
    'ENROLLED' AS stage_code,
    'Program Enrolled' AS stage_name,
    t.enrolled_learners AS learner_count,
    100.0 AS retention_pct,
    NULL AS avg_score_pct
FROM total_enrolled t
UNION ALL
SELECT
    mc.module_order AS stage_order,
    mc.module_id AS stage_code,
    mc.module_name AS stage_name,
    mc.completed_learners AS learner_count,
    ROUND(100.0 * mc.completed_learners / t.enrolled_learners, 2) AS retention_pct,
    mc.avg_score_pct
FROM module_counts mc
CROSS JOIN total_enrolled t
ORDER BY stage_order ASC;

-- 2. Cohort-Level Certification & Assessment KPIs
CREATE VIEW mart_cohort_performance AS
WITH learner_progress AS (
    SELECT
        l.learner_id,
        l.cohort_id,
        COUNT(DISTINCT CASE WHEN f.passed_flag = 1 THEN f.module_id END) AS modules_passed,
        AVG(f.score_pct) AS learner_avg_score
    FROM dim_learner l
    LEFT JOIN fact_module_completions f ON l.learner_id = f.learner_id
    GROUP BY l.learner_id, l.cohort_id
)
SELECT
    cohort_id,
    COUNT(*) AS enrolled_learners,
    SUM(CASE WHEN modules_passed = 5 THEN 1 ELSE 0 END) AS certified_learners,
    ROUND(100.0 * SUM(CASE WHEN modules_passed = 5 THEN 1 ELSE 0 END) / COUNT(*), 2) AS certification_rate_pct,
    ROUND(AVG(modules_passed), 2) AS avg_modules_passed,
    ROUND(AVG(learner_avg_score), 2) AS avg_exam_score_pct
FROM learner_progress
GROUP BY cohort_id
ORDER BY cohort_id ASC;

-- 3. Sector-Level AI Automation Financial ROI & Payback Period
CREATE VIEW mart_sector_roi AS
WITH company_stats AS (
    SELECT
        sector,
        COUNT(*) AS sme_count,
        ROUND(SUM(program_cost_eur), 2) AS training_investment_eur
    FROM dim_company
    GROUP BY sector
),
learner_cert AS (
    SELECT
        c.sector,
        COUNT(DISTINCT l.learner_id) AS total_learners,
        COUNT(DISTINCT CASE WHEN lp.modules_passed = 5 THEN l.learner_id END) AS certified_learners
    FROM dim_learner l
    INNER JOIN dim_company c ON l.company_id = c.company_id
    LEFT JOIN (
        SELECT learner_id, COUNT(DISTINCT CASE WHEN passed_flag = 1 THEN module_id END) AS modules_passed
        FROM fact_module_completions
        GROUP BY learner_id
    ) lp ON l.learner_id = lp.learner_id
    GROUP BY c.sector
),
auto_stats AS (
    SELECT
        c.sector,
        COUNT(a.deployment_id) AS deployed_automations,
        ROUND(COALESCE(SUM(a.monthly_hours_saved), 0), 2) AS monthly_hours_saved,
        ROUND(COALESCE(SUM(a.annual_labor_savings_eur), 0), 2) AS annual_labor_savings_eur,
        ROUND(COALESCE(SUM(a.implementation_cost_eur), 0), 2) AS impl_investment_eur
    FROM dim_company c
    LEFT JOIN fact_automation_roi a ON c.company_id = a.company_id
    GROUP BY c.sector
)
SELECT
    cs.sector,
    cs.sme_count,
    lc.total_learners,
    lc.certified_learners,
    aus.deployed_automations,
    aus.monthly_hours_saved,
    aus.annual_labor_savings_eur,
    ROUND(cs.training_investment_eur + aus.impl_investment_eur, 2) AS total_investment_eur,
    ROUND(aus.annual_labor_savings_eur - (cs.training_investment_eur + aus.impl_investment_eur), 2) AS net_year1_benefit_eur,
    ROUND(
        100.0 * (aus.annual_labor_savings_eur - (cs.training_investment_eur + aus.impl_investment_eur))
        / (cs.training_investment_eur + aus.impl_investment_eur),
        1
    ) AS roi_year1_pct,
    ROUND(
        (cs.training_investment_eur + aus.impl_investment_eur) / (aus.annual_labor_savings_eur / 12.0),
        1
    ) AS payback_months
FROM company_stats cs
INNER JOIN learner_cert lc ON cs.sector = lc.sector
INNER JOIN auto_stats aus ON cs.sector = aus.sector
ORDER BY roi_year1_pct DESC;

-- 4. Medallion Data-Quality & Lineage Audit
CREATE VIEW mart_data_quality_lineage AS
SELECT
    'companies' AS entity,
    (SELECT COUNT(*) FROM bronze_companies) AS bronze_rows,
    (SELECT COUNT(*) FROM silver_companies) AS silver_rows,
    (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_companies') AS quarantined_rows,
    (SELECT COUNT(*) FROM bronze_companies)
        - (SELECT COUNT(*) FROM silver_companies)
        - (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_companies') AS duplicates_removed
UNION ALL
SELECT
    'learners',
    (SELECT COUNT(*) FROM bronze_learners),
    (SELECT COUNT(*) FROM silver_learners),
    (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_learners'),
    (SELECT COUNT(*) FROM bronze_learners)
        - (SELECT COUNT(*) FROM silver_learners)
        - (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_learners')
UNION ALL
SELECT
    'module_events',
    (SELECT COUNT(*) FROM bronze_module_events),
    (SELECT COUNT(*) FROM silver_module_events),
    (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_module_events'),
    (SELECT COUNT(*) FROM bronze_module_events)
        - (SELECT COUNT(*) FROM silver_module_events)
        - (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_module_events')
UNION ALL
SELECT
    'automation_deployments',
    (SELECT COUNT(*) FROM bronze_automation_deployments),
    (SELECT COUNT(*) FROM silver_automation_deployments),
    (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_automation_deployments'),
    (SELECT COUNT(*) FROM bronze_automation_deployments)
        - (SELECT COUNT(*) FROM silver_automation_deployments)
        - (SELECT COUNT(*) FROM silver_quarantine WHERE source_table = 'bronze_automation_deployments');
