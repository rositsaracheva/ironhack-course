-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Part 3 — Step 1: Gold Layer Star Schema & Analytics Tables
-- MAGIC
-- MAGIC **Project:** Job Market Analytics Pipeline for Data Engineers (*SwipeHire*)
-- MAGIC
-- MAGIC **What I am building in this notebook:**
-- MAGIC I model my cleaned Silver tables (`workspace.jm_silver.jobs_clean` and `workspace.jm_silver.job_skills`) into a **Kimball Star Schema** inside `workspace.jm_gold`, ready for both my **Databricks AI/BI Dashboard (Part 4)** and my **SwipeHire Matching Engine & App (Parts 5–6)**:
-- MAGIC
-- MAGIC | Gold Table | Role in Star Schema | Grain (1 row per...) |
-- MAGIC | :--- | :--- | :--- |
-- MAGIC | `dim_company` | Dimension | Unique hiring company |
-- MAGIC | `dim_location` | Dimension | Unique `(country, location_raw, work_mode)` combination |
-- MAGIC | `dim_skill` | Dimension | Unique technical skill + category |
-- MAGIC | `dim_date` | Dimension | Unique calendar publication date |
-- MAGIC | `fact_job_posting` | Fact Table | Unique job posting (with foreign keys to all dimensions) |
-- MAGIC | `bridge_job_skill` | Bridge Table | Unique `(job_id, skill_key)` pair (many-to-many link) |
-- MAGIC | `agg_skill_demand` | Pre-computed Mart | Skill demand, remote/hybrid/on-site split & average EUR salary |
-- MAGIC | `agg_skill_cooccurrence` | Pre-computed Mart | Pairs of skills that most often appear together in Data Roles |

-- COMMAND ----------

-- =============================================================================
-- 1. Dimension: dim_company (1 row per unique hiring company)
-- =============================================================================
-- I generate a deterministic surrogate key (company_key) using MD5 on the
-- lowercased company name so joins are fast and consistent across re-runs.
CREATE OR REPLACE TABLE workspace.jm_gold.dim_company AS
SELECT
    MD5(LOWER(TRIM(company_name)))                       AS company_key,
    MAX(TRIM(company_name))                              AS company_name,
    MAX(NULLIF(company_logo, ''))                        AS company_logo,
    COUNT(DISTINCT job_id)                               AS total_open_roles,
    SUM(CASE WHEN is_data_role THEN 1 ELSE 0 END)        AS data_open_roles,
    ROUND(AVG(salary_mid_eur_yr), 0)                     AS avg_salary_eur_yr,
    COUNT(DISTINCT work_mode)                            AS work_modes_offered
FROM workspace.jm_silver.jobs_clean
GROUP BY LOWER(TRIM(company_name));

-- COMMAND ----------

-- =============================================================================
-- 2. Dimension: dim_location (1 row per unique country + raw location + work_mode)
-- =============================================================================
-- Keeping work_mode inside dim_location (as well as on the fact table) lets me
-- slice geography cleanly by remote vs hybrid vs on-site.
CREATE OR REPLACE TABLE workspace.jm_gold.dim_location AS
SELECT DISTINCT
    MD5(CONCAT_WS('|',
        COALESCE(country, 'Unknown'),
        COALESCE(location_raw, 'Unknown'),
        work_mode
    ))                                                   AS location_key,
    COALESCE(country, 'Unknown')                         AS country,
    COALESCE(location_raw, 'Unknown')                    AS location_raw,
    work_mode
FROM workspace.jm_silver.jobs_clean;

-- COMMAND ----------

-- =============================================================================
-- 3. Dimension: dim_skill (1 row per unique extracted skill)
-- =============================================================================
-- I store each skill with its category (Language, Data Engineering, Cloud, etc.)
-- and summary mention counts so dashboards can rank skills immediately.
CREATE OR REPLACE TABLE workspace.jm_gold.dim_skill AS
SELECT
    MD5(LOWER(skill_name))                               AS skill_key,
    skill_name,
    skill_category,
    COUNT(DISTINCT job_id)                               AS total_mentions,
    COUNT(DISTINCT CASE WHEN is_data_role THEN job_id END) AS data_role_mentions
FROM workspace.jm_silver.job_skills
GROUP BY skill_name, skill_category;

-- COMMAND ----------

-- =============================================================================
-- 4. Dimension: dim_date (1 row per unique publication date)
-- =============================================================================
-- I build an integer YYYYMMDD date_key (classic data warehouse practice) plus
-- human-readable year, month, day of week, and weekend flag for trend charts.
CREATE OR REPLACE TABLE workspace.jm_gold.dim_date AS
WITH unique_dates AS (
    SELECT DISTINCT CAST(published_at AS DATE) AS full_date
    FROM workspace.jm_silver.jobs_clean
    WHERE published_at IS NOT NULL
)
SELECT
    CAST(DATE_FORMAT(full_date, 'yyyyMMdd') AS INT)      AS date_key,
    full_date,
    YEAR(full_date)                                      AS year,
    MONTH(full_date)                                     AS month,
    DATE_FORMAT(full_date, 'MMMM')                       AS month_name,
    WEEKOFYEAR(full_date)                                AS week_of_year,
    DATE_FORMAT(full_date, 'EEEE')                       AS day_name,
    CASE WHEN DAYOFWEEK(full_date) IN (1, 7) THEN true ELSE false END AS is_weekend
FROM unique_dates;

-- COMMAND ----------

-- =============================================================================
-- 5. Fact Table: fact_job_posting (1 row per unique job posting)
-- =============================================================================
-- This is the central table of my Star Schema. It links to dim_company,
-- dim_location, and dim_date via surrogate keys and stores all measures
-- (normalised EUR salaries, skill_count) and attributes needed by the dashboard
-- and the SwipeHire matching app (including job_url for source attribution).
CREATE OR REPLACE TABLE workspace.jm_gold.fact_job_posting AS
SELECT
    j.job_id,
    MD5(LOWER(TRIM(j.company_name)))                     AS company_key,
    MD5(CONCAT_WS('|',
        COALESCE(j.country, 'Unknown'),
        COALESCE(j.location_raw, 'Unknown'),
        j.work_mode
    ))                                                   AS location_key,
    CAST(DATE_FORMAT(CAST(j.published_at AS DATE), 'yyyyMMdd') AS INT) AS published_date_key,
    j.source_name,
    j.title,
    TRIM(j.company_name)                                 AS company_name,
    j.company_logo,
    j.country,
    j.location_raw,
    j.work_mode,
    j.employment_type,
    j.seniority,
    j.is_data_role,
    j.role_category,
    j.salary_min_eur_yr,
    j.salary_max_eur_yr,
    j.salary_mid_eur_yr,
    j.salary_currency_orig,
    j.skill_count,
    j.skills,
    j.description_clean,
    j.job_url,
    CAST(j.published_at AS DATE)                         AS published_date,
    j.ingested_at
FROM workspace.jm_silver.jobs_clean j;

-- COMMAND ----------

-- =============================================================================
-- 6. Bridge Table: bridge_job_skill (many-to-many link: jobs <-> skills)
-- =============================================================================
-- Because one job requires many skills and one skill appears in many jobs,
-- I use a bridge table connecting fact_job_posting.job_id to dim_skill.skill_key.
CREATE OR REPLACE TABLE workspace.jm_gold.bridge_job_skill AS
SELECT DISTINCT
    s.job_id,
    MD5(LOWER(s.skill_name))                             AS skill_key,
    s.skill_name,
    s.skill_category,
    s.is_data_role,
    s.work_mode
FROM workspace.jm_silver.job_skills s;

-- COMMAND ----------

-- =============================================================================
-- 7. Analytics Mart: agg_skill_demand (Skill Demand + Salary + Work Mode Split)
-- =============================================================================
-- I pre-compute skill demand joined with annual EUR salaries so my Skills Radar
-- dashboard page loads instantly on the 2X-Small SQL Warehouse.
CREATE OR REPLACE TABLE workspace.jm_gold.agg_skill_demand AS
SELECT
    b.skill_name,
    b.skill_category,
    b.is_data_role,
    COUNT(DISTINCT b.job_id)                             AS job_mentions,
    SUM(CASE WHEN f.work_mode = 'remote'  THEN 1 ELSE 0 END) AS remote_mentions,
    SUM(CASE WHEN f.work_mode = 'hybrid'  THEN 1 ELSE 0 END) AS hybrid_mentions,
    SUM(CASE WHEN f.work_mode = 'on-site' THEN 1 ELSE 0 END) AS onsite_mentions,
    COUNT(f.salary_mid_eur_yr)                           AS jobs_with_salary,
    ROUND(AVG(f.salary_mid_eur_yr), 0)                   AS avg_salary_eur_yr,
    ROUND(PERCENTILE_APPROX(f.salary_mid_eur_yr, 0.5), 0) AS median_salary_eur_yr
FROM workspace.jm_gold.bridge_job_skill b
JOIN workspace.jm_gold.fact_job_posting f
  ON b.job_id = f.job_id
GROUP BY b.skill_name, b.skill_category, b.is_data_role;

-- COMMAND ----------

-- =============================================================================
-- 8. Analytics Mart: agg_skill_cooccurrence (Which Skills Appear Together?)
-- =============================================================================
-- I self-join bridge_job_skill on job_id (using skill_a < skill_b to avoid
-- duplicates and self-pairs) so recruiters & job seekers can see which tool
-- stacks employers actually ask for together (e.g. Python + SQL, Spark + Databricks).
CREATE OR REPLACE TABLE workspace.jm_gold.agg_skill_cooccurrence AS
SELECT
    a.skill_name                                         AS skill_a,
    b.skill_name                                         AS skill_b,
    COUNT(DISTINCT a.job_id)                             AS cooccurrence_count
FROM workspace.jm_gold.bridge_job_skill a
JOIN workspace.jm_gold.bridge_job_skill b
  ON a.job_id = b.job_id
 AND a.skill_name < b.skill_name
WHERE a.is_data_role = true
  AND b.is_data_role = true
GROUP BY a.skill_name, b.skill_name
HAVING COUNT(DISTINCT a.job_id) >= 3
ORDER BY cooccurrence_count DESC;

-- COMMAND ----------

-- =============================================================================
-- 9. Verify All Gold Star Schema & Analytics Tables
-- =============================================================================
SELECT 'dim_company'            AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.dim_company
UNION ALL
SELECT 'dim_location'           AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.dim_location
UNION ALL
SELECT 'dim_skill'              AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.dim_skill
UNION ALL
SELECT 'dim_date'               AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.dim_date
UNION ALL
SELECT 'fact_job_posting'       AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.fact_job_posting
UNION ALL
SELECT 'bridge_job_skill'       AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.bridge_job_skill
UNION ALL
SELECT 'agg_skill_demand'       AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.agg_skill_demand
UNION ALL
SELECT 'agg_skill_cooccurrence' AS gold_table, COUNT(*) AS row_count FROM workspace.jm_gold.agg_skill_cooccurrence;

-- COMMAND ----------

-- I peek at the Top 10 skill pairs requested together in Data Roles
SELECT * FROM workspace.jm_gold.agg_skill_cooccurrence LIMIT 10;
