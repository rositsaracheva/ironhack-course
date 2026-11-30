# Databricks notebook source
# MAGIC %md
# MAGIC # Part 2 — Step 1: Bronze Layer Ingestion (Raw JSON → Delta Tables)
# MAGIC
# MAGIC **Project:** Job Market Analytics Pipeline for Data Engineers (*SwipeHire*)
# MAGIC
# MAGIC **What I am doing in this notebook:**
# MAGIC I read the raw JSON snapshots that Apache NiFi downloaded from my 4 job APIs (**Jobicy**, **RemoteOK**, **Arbeitnow**, and **Himalayas**) and uploaded into my Databricks Unity Catalog Volume (`/Volumes/workspace/jm_bronze/raw_files/`).
# MAGIC
# MAGIC I load each source into its own **Bronze Delta table** inside `workspace.jm_bronze`:
# MAGIC - `workspace.jm_bronze.jobicy_jobs_raw`
# MAGIC - `workspace.jm_bronze.remoteok_jobs_raw`
# MAGIC - `workspace.jm_bronze.arbeitnow_jobs_raw`
# MAGIC - `workspace.jm_bronze.himalayas_jobs_raw`
# MAGIC
# MAGIC **Why I store each job as a raw JSON string (`raw_payload`) + metadata columns:**
# MAGIC In the Bronze layer, I keep the raw data untouched so it is 100% lossless and never breaks if an API adds or changes a field tomorrow. I also add lineage columns (`source_name`, `source_file`, `ingested_at`) so I always know which exact NiFi file every row came from.

# COMMAND ----------

# I import Python's built-in modules for finding files, reading JSON, and timestamps
import glob
import json
import os
from datetime import datetime, timezone

# I import PySpark schema types so I can define an explicit, reliable schema for my Bronze tables
from pyspark.sql.types import StructType, StructField, StringType

# COMMAND ----------

# I set the base path to my Unity Catalog Volume where Step 9 uploaded all raw JSON files
VOLUME_BASE_PATH = "/Volumes/workspace/jm_bronze/raw_files"

# I set the target schema in Unity Catalog for all Bronze tables
BRONZE_SCHEMA = "workspace.jm_bronze"

# I define one clean, uniform schema for all 4 Bronze tables:
# - source_name: which API the job came from (jobicy, remoteok, arbeitnow, himalayas)
# - source_job_id: the original ID or slug from that API (useful for tracing & deduplication)
# - source_file: the exact JSON filename written by NiFi (for data lineage)
# - ingested_at: UTC timestamp of when I loaded this file into Bronze
# - raw_payload: the complete, untouched raw JSON object for that single job posting
BRONZE_TABLE_SCHEMA = StructType([
    StructField("source_name", StringType(), False),
    StructField("source_job_id", StringType(), True),
    StructField("source_file", StringType(), False),
    StructField("ingested_at", StringType(), False),
    StructField("raw_payload", StringType(), False),
])

print(f"Reading raw files from: {VOLUME_BASE_PATH}")
print(f"Writing Bronze tables to: {BRONZE_SCHEMA}")

# COMMAND ----------

def extract_jobs_from_file(source_name: str, file_path: str) -> list:
    """
    I read one raw JSON file and extract its list of job dictionaries.
    Each API wraps its job list in a slightly different JSON structure, so I
    handle each source cleanly here without losing any fields inside each job.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if source_name == "remoteok":
        # RemoteOK returns a top-level JSON list where item [0] is a legal/terms
        # notice (not a real job), so I skip item [0] when it contains "legal"
        if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict) and "legal" in data[0]:
            return data[1:]
        return data if isinstance(data, list) else []

    elif source_name == "arbeitnow":
        # Arbeitnow wraps its job list inside the "data" key
        return data.get("data", []) if isinstance(data, dict) else []

    else:
        # Both Jobicy and Himalayas wrap their job list inside the "jobs" key
        return data.get("jobs", []) if isinstance(data, dict) else []


def extract_source_job_id(source_name: str, job: dict) -> str:
    """
    I pull out each API's native identifier for a job posting as a string,
    so I can trace any row back to the original API response.
    """
    if source_name == "jobicy":
        return str(job.get("id") or job.get("jobSlug") or "")
    elif source_name == "remoteok":
        return str(job.get("id") or job.get("slug") or "")
    elif source_name == "arbeitnow":
        return str(job.get("slug") or job.get("url") or "")
    elif source_name == "himalayas":
        return str(job.get("guid") or job.get("applicationLink") or "")
    return ""


def load_source_to_bronze(source_name: str) -> int:
    """
    I find every JSON snapshot for a given source inside my Unity Catalog Volume,
    build a Bronze Spark DataFrame with lineage columns, and save it as a Delta
    table (workspace.jm_bronze.<source_name>_jobs_raw).
    """
    source_folder = os.path.join(VOLUME_BASE_PATH, source_name)
    json_files = sorted(glob.glob(os.path.join(source_folder, "*.json")))

    if not json_files:
        print(f"⚠️ No JSON files found for '{source_name}' in {source_folder}")
        return 0

    # I capture one consistent UTC ingestion timestamp for this load
    ingested_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = []

    for file_path in json_files:
        file_name = os.path.basename(file_path)
        jobs = extract_jobs_from_file(source_name, file_path)
        print(f"  [{source_name}] Read {len(jobs)} jobs from {file_name}")

        for job in jobs:
            rows.append((
                source_name,
                extract_source_job_id(source_name, job),
                file_name,
                ingested_at,
                # I serialize the full raw job dictionary back to a compact JSON string
                # so every single original field is preserved untouched in Bronze
                json.dumps(job, ensure_ascii=False),
            ))

    # I convert the list of raw rows into a Spark DataFrame using my explicit schema
    df_bronze = spark.createDataFrame(rows, schema=BRONZE_TABLE_SCHEMA)

    # I write the DataFrame as a managed Delta table in workspace.jm_bronze
    # Using overwrite makes this notebook safe and idempotent to re-run anytime
    target_table = f"{BRONZE_SCHEMA}.{source_name}_jobs_raw"
    (
        df_bronze.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"✅ Saved {len(rows)} rows to {target_table}\n")
    return len(rows)

# COMMAND ----------

# I run the Bronze load for all 4 job API sources
SOURCES = ["jobicy", "remoteok", "arbeitnow", "himalayas"]

summary = {}
for src in SOURCES:
    summary[src] = load_source_to_bronze(src)

print("=== Bronze Ingestion Summary ===")
for src, count in summary.items():
    print(f"  workspace.jm_bronze.{src}_jobs_raw : {count} rows")
print(f"  TOTAL BRONZE ROWS : {sum(summary.values())}")

# COMMAND ----------

# I verify all 4 Bronze tables directly with SQL to confirm row counts and sample data
display(spark.sql("""
    SELECT 'jobicy_jobs_raw'    AS bronze_table, COUNT(*) AS row_count, MIN(source_file) AS sample_file FROM workspace.jm_bronze.jobicy_jobs_raw
    UNION ALL
    SELECT 'remoteok_jobs_raw'  AS bronze_table, COUNT(*) AS row_count, MIN(source_file) AS sample_file FROM workspace.jm_bronze.remoteok_jobs_raw
    UNION ALL
    SELECT 'arbeitnow_jobs_raw' AS bronze_table, COUNT(*) AS row_count, MIN(source_file) AS sample_file FROM workspace.jm_bronze.arbeitnow_jobs_raw
    UNION ALL
    SELECT 'himalayas_jobs_raw' AS bronze_table, COUNT(*) AS row_count, MIN(source_file) AS sample_file FROM workspace.jm_bronze.himalayas_jobs_raw
"""))

# COMMAND ----------

# I peek at 2 sample rows from jobicy_jobs_raw to verify the lineage columns and raw JSON payload
display(spark.table("workspace.jm_bronze.jobicy_jobs_raw").limit(2))
