-- 05_quality_tests.sql
-- Automated dbt-style SQL assertions: every check MUST return 0 failing rows.

SELECT 'test_unique_dim_company' AS test_name, COUNT(*) AS failing_rows
FROM (SELECT company_id FROM dim_company GROUP BY company_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'test_unique_dim_learner', COUNT(*)
FROM (SELECT learner_id FROM dim_learner GROUP BY learner_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'test_unique_learner_module_grain', COUNT(*)
FROM (SELECT learner_id, module_id FROM fact_module_completions GROUP BY learner_id, module_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'test_fk_learners_to_companies', COUNT(*)
FROM dim_learner l LEFT JOIN dim_company c ON l.company_id = c.company_id WHERE c.company_id IS NULL
UNION ALL
SELECT 'test_fk_completions_to_learners', COUNT(*)
FROM fact_module_completions f LEFT JOIN dim_learner l ON f.learner_id = l.learner_id WHERE l.learner_id IS NULL
UNION ALL
SELECT 'test_fk_automations_to_companies', COUNT(*)
FROM fact_automation_roi a LEFT JOIN dim_company c ON a.company_id = c.company_id WHERE c.company_id IS NULL
UNION ALL
SELECT 'test_score_range_0_100', COUNT(*)
FROM fact_module_completions WHERE score_pct < 0 OR score_pct > 100
UNION ALL
SELECT 'test_positive_automation_savings', COUNT(*)
FROM fact_automation_roi WHERE monthly_hours_saved <= 0 OR annual_labor_savings_eur <= 0;
