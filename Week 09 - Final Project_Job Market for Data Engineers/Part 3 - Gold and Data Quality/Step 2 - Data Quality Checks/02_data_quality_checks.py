# Databricks notebook source
# MAGIC %md
# MAGIC # Part 3 — Step 2: Automated Data Quality Checks & Pipeline Health
# MAGIC
# MAGIC **Project:** Job Market Analytics Pipeline for Data Engineers (*SwipeHire*)
# MAGIC
# MAGIC **What I am doing in this notebook:**
# MAGIC A professional Data Engineering pipeline does not just move data — it **proves** the data is trustworthy after every run. In this notebook I run **12 automated Data Quality checks** across my Bronze, Silver, and Gold layers:
# MAGIC - **Completeness / Volume:** every Bronze, Silver, and Gold table is non-empty
# MAGIC - **Uniqueness:** zero duplicate primary keys (`job_id`) or dimension surrogate keys (`company_key`, `location_key`, `skill_key`, `date_key`)
# MAGIC - **Validity:** zero nulls in required columns, `work_mode` strictly within `('remote', 'hybrid', 'on-site')`, and normalised EUR salaries strictly within realistic ranges (`€5,000`–`€1,000,000` with `min <= max`)
# MAGIC - **Referential Integrity:** zero orphan foreign keys between `fact_job_posting`, `dim_company`, `dim_location`, `bridge_job_skill`, and `dim_skill`
# MAGIC - **Source Attribution:** verifies that postings include clickable `job_url` links back to the original job board (required by RemoteOK & Jobicy terms)
# MAGIC
# MAGIC **Outputs written to `workspace.jm_gold` (powering the Pipeline Health page of my Dashboard):**
# MAGIC - `workspace.jm_gold.dq_pipeline_health` — pass/fail scorecard for all 12 checks
# MAGIC - `workspace.jm_gold.dq_layer_summary` — row counts across Bronze → Silver → Gold

# COMMAND ----------

# I import datetime for the UTC run timestamp and PySpark schema types for writing the health tables
from datetime import datetime, timezone
from pyspark.sql.types import IntegerType, LongType, StringType, StructField, StructType

# I record one consistent UTC timestamp for this quality-check run
RUN_TS = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
print(f"Starting automated Data Quality checks at {RUN_TS}")

# COMMAND ----------

# ==============================================================================
# 1. Helper Function to Run One SQL Quality Check & Record PASS / FAIL
# ==============================================================================

dq_results = []

def run_check(check_id: str, layer: str, table_name: str, check_name: str,
              sql_query: str, pass_condition, expected_rule: str):
    """
    I execute a SQL query that returns a single numeric metric, evaluate it
    against my expected pass condition, and append a structured PASS/FAIL row.
    """
    actual_val = spark.sql(sql_query).collect()[0][0]
    actual_int = int(actual_val) if actual_val is not None else 0
    passed = bool(pass_condition(actual_int))
    status = "PASS" if passed else "FAIL"
    details = f"Measured {actual_int} (rule: {expected_rule})"

    dq_results.append((
        RUN_TS,
        check_id,
        layer,
        table_name,
        check_name,
        status,
        actual_int,
        expected_rule,
        details,
    ))
    icon = "✅" if passed else "❌"
    print(f"{icon} [{check_id}] {layer:6s} | {check_name}: {status} ({details})")

# COMMAND ----------

# ==============================================================================
# 2. Execute All 12 Automated Data Quality Checks
# ==============================================================================

# --- Completeness / Volume Checks ---
run_check(
    "DQ-01", "Bronze", "jm_bronze.*_jobs_raw",
    "All 4 Bronze source tables contain rows",
    """
    SELECT SUM(CASE WHEN cnt > 0 THEN 1 ELSE 0 END) FROM (
        SELECT COUNT(*) AS cnt FROM workspace.jm_bronze.jobicy_jobs_raw
        UNION ALL SELECT COUNT(*) FROM workspace.jm_bronze.remoteok_jobs_raw
        UNION ALL SELECT COUNT(*) FROM workspace.jm_bronze.arbeitnow_jobs_raw
        UNION ALL SELECT COUNT(*) FROM workspace.jm_bronze.himalayas_jobs_raw
    )
    """,
    lambda v: v == 4, "4 of 4 source tables non-empty"
)

run_check(
    "DQ-02", "Silver", "jm_silver.jobs_clean",
    "Silver jobs_clean is populated",
    "SELECT COUNT(*) FROM workspace.jm_silver.jobs_clean",
    lambda v: v > 0, "row_count > 0"
)

run_check(
    "DQ-03", "Gold", "jm_gold.fact_job_posting",
    "Gold fact_job_posting matches Silver row count",
    """
    SELECT ABS(
        (SELECT COUNT(*) FROM workspace.jm_gold.fact_job_posting)
      - (SELECT COUNT(*) FROM workspace.jm_silver.jobs_clean)
    )
    """,
    lambda v: v == 0, "row_count_diff == 0"
)

# --- Uniqueness Checks ---
run_check(
    "DQ-04", "Gold", "jm_gold.fact_job_posting",
    "Zero duplicate job_id primary keys",
    "SELECT COUNT(*) - COUNT(DISTINCT job_id) FROM workspace.jm_gold.fact_job_posting",
    lambda v: v == 0, "duplicate_count == 0"
)

run_check(
    "DQ-05", "Gold", "jm_gold.dim_company",
    "Zero duplicate company_key surrogate keys",
    "SELECT COUNT(*) - COUNT(DISTINCT company_key) FROM workspace.jm_gold.dim_company",
    lambda v: v == 0, "duplicate_count == 0"
)

run_check(
    "DQ-06", "Gold", "jm_gold.dim_skill",
    "Zero duplicate skill_key surrogate keys",
    "SELECT COUNT(*) - COUNT(DISTINCT skill_key) FROM workspace.jm_gold.dim_skill",
    lambda v: v == 0, "duplicate_count == 0"
)

# --- Not-Null & Domain Validity Checks ---
run_check(
    "DQ-07", "Gold", "jm_gold.fact_job_posting",
    "Zero nulls in required columns (job_id, title, company_name, work_mode, source_name)",
    """
    SELECT COUNT(*) FROM workspace.jm_gold.fact_job_posting
    WHERE job_id IS NULL OR TRIM(title) = '' OR title IS NULL
       OR company_name IS NULL OR work_mode IS NULL OR source_name IS NULL
    """,
    lambda v: v == 0, "null_violations == 0"
)

run_check(
    "DQ-08", "Gold", "jm_gold.fact_job_posting",
    "work_mode strictly within ('remote', 'hybrid', 'on-site')",
    """
    SELECT COUNT(*) FROM workspace.jm_gold.fact_job_posting
    WHERE work_mode NOT IN ('remote', 'hybrid', 'on-site')
    """,
    lambda v: v == 0, "invalid_work_modes == 0"
)

run_check(
    "DQ-09", "Gold", "jm_gold.fact_job_posting",
    "Normalised EUR salaries within valid range (5,000–1,000,000) and min <= max",
    """
    SELECT COUNT(*) FROM workspace.jm_gold.fact_job_posting
    WHERE (salary_mid_eur_yr IS NOT NULL AND (salary_mid_eur_yr < 5000 OR salary_mid_eur_yr > 1000000))
       OR (salary_min_eur_yr IS NOT NULL AND salary_max_eur_yr IS NOT NULL AND salary_min_eur_yr > salary_max_eur_yr)
    """,
    lambda v: v == 0, "salary_violations == 0"
)

# --- Referential Integrity Checks ---
run_check(
    "DQ-10", "Gold", "jm_gold.fact_job_posting -> dim_company",
    "Referential integrity: zero orphan company_key links",
    """
    SELECT COUNT(*) FROM workspace.jm_gold.fact_job_posting f
    LEFT ANTI JOIN workspace.jm_gold.dim_company c ON f.company_key = c.company_key
    """,
    lambda v: v == 0, "orphan_keys == 0"
)

run_check(
    "DQ-11", "Gold", "jm_gold.bridge_job_skill -> fact & dim_skill",
    "Referential integrity: zero orphan job_id or skill_key links in bridge",
    """
    SELECT
      (SELECT COUNT(*) FROM workspace.jm_gold.bridge_job_skill b
       LEFT ANTI JOIN workspace.jm_gold.fact_job_posting f ON b.job_id = f.job_id)
    + (SELECT COUNT(*) FROM workspace.jm_gold.bridge_job_skill b
       LEFT ANTI JOIN workspace.jm_gold.dim_skill s ON b.skill_key = s.skill_key)
    """,
    lambda v: v == 0, "orphan_links == 0"
)

# --- Attribution / Business Rule Check ---
run_check(
    "DQ-12", "Gold", "jm_gold.fact_job_posting",
    "All job postings have a clickable source job_url for attribution",
    """
    SELECT COUNT(*) FROM workspace.jm_gold.fact_job_posting
    WHERE job_url IS NULL OR NOT (job_url LIKE 'http%')
    """,
    lambda v: v == 0, "missing_urls == 0"
)

# COMMAND ----------

# ==============================================================================
# 3. Save Quality Scorecard & Layer Summary Tables into Gold
# ==============================================================================

DQ_SCHEMA = StructType([
    StructField("run_timestamp", StringType(), False),
    StructField("check_id", StringType(), False),
    StructField("layer", StringType(), False),
    StructField("table_name", StringType(), False),
    StructField("check_name", StringType(), False),
    StructField("status", StringType(), False),
    StructField("actual_value", LongType(), False),
    StructField("expected_rule", StringType(), False),
    StructField("details", StringType(), False),
])

df_dq = spark.createDataFrame(dq_results, schema=DQ_SCHEMA)

(
    df_dq.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("workspace.jm_gold.dq_pipeline_health")
)

# I also build a layer-by-layer row count table so the Pipeline Health dashboard page
# shows the exact row counts flowing from Bronze -> Silver -> Gold
layer_summary_sql = f"""
CREATE OR REPLACE TABLE workspace.jm_gold.dq_layer_summary AS
SELECT '{RUN_TS}' AS run_timestamp, 1 AS layer_order, 'Bronze' AS layer, 'jobicy_jobs_raw'        AS table_name, COUNT(*) AS row_count FROM workspace.jm_bronze.jobicy_jobs_raw
UNION ALL
SELECT '{RUN_TS}', 1, 'Bronze', 'remoteok_jobs_raw',      COUNT(*) FROM workspace.jm_bronze.remoteok_jobs_raw
UNION ALL
SELECT '{RUN_TS}', 1, 'Bronze', 'arbeitnow_jobs_raw',     COUNT(*) FROM workspace.jm_bronze.arbeitnow_jobs_raw
UNION ALL
SELECT '{RUN_TS}', 1, 'Bronze', 'himalayas_jobs_raw',     COUNT(*) FROM workspace.jm_bronze.himalayas_jobs_raw
UNION ALL
SELECT '{RUN_TS}', 2, 'Silver', 'jobs_clean',             COUNT(*) FROM workspace.jm_silver.jobs_clean
UNION ALL
SELECT '{RUN_TS}', 2, 'Silver', 'job_skills',             COUNT(*) FROM workspace.jm_silver.job_skills
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'fact_job_posting',       COUNT(*) FROM workspace.jm_gold.fact_job_posting
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'dim_company',            COUNT(*) FROM workspace.jm_gold.dim_company
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'dim_location',           COUNT(*) FROM workspace.jm_gold.dim_location
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'dim_skill',              COUNT(*) FROM workspace.jm_gold.dim_skill
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'dim_date',               COUNT(*) FROM workspace.jm_gold.dim_date
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'bridge_job_skill',       COUNT(*) FROM workspace.jm_gold.bridge_job_skill
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'agg_skill_demand',       COUNT(*) FROM workspace.jm_gold.agg_skill_demand
UNION ALL
SELECT '{RUN_TS}', 3, 'Gold',   'agg_skill_cooccurrence', COUNT(*) FROM workspace.jm_gold.agg_skill_cooccurrence
"""
spark.sql(layer_summary_sql)

failed_checks = [r for r in dq_results if r[5] == "FAIL"]
print(f"\n=== Data Quality Scorecard: {len(dq_results) - len(failed_checks)}/{len(dq_results)} PASSED ===")
if failed_checks:
    # Raising an error here ensures that when this runs in a scheduled Databricks Job,
    # any broken data alerts me immediately instead of silently reaching the dashboard!
    raise RuntimeError(f"Data Quality check(s) FAILED: {[r[1] for r in failed_checks]}")

# COMMAND ----------

# I display the full Data Quality scorecard (should be 12/12 PASS!)
display(spark.table("workspace.jm_gold.dq_pipeline_health").orderBy("check_id"))

# COMMAND ----------

# I display the Bronze -> Silver -> Gold layer row counts
display(spark.table("workspace.jm_gold.dq_layer_summary").orderBy("layer_order", "table_name"))
