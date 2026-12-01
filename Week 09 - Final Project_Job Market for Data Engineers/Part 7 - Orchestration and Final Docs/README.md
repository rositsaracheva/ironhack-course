# Part 7 — Orchestration and Final Docs

**Goal of this part:** automate the entire Bronze → Silver → Gold → Data Quality Gate → Match Engine pipeline as a **scheduled 5-task Serverless Databricks Lakeflow Job**, verify an end-to-end green run, and finalize my portfolio documentation!

**Status:** ✅ Complete & Verified!

## Live Job Details (Databricks Lakeflow Jobs)

- **Job Name:** `Part 7 - Job Market End-to-End Lakehouse Pipeline`
- **Job ID:** `542001045332641`
- **Schedule:** Daily at **07:00 Europe/Madrid** (`0 0 7 * * ?`, `UNPAUSED`) on Serverless `STANDARD` compute
- **Databricks URL:** `https://dbc-9044289c-3f13.cloud.databricks.com/jobs/542001045332641?o=7474645737278966`

## Where is everything in this part?

| Step | What I did | Folder / file |
| :--- | :--- | :--- |
| 1 | Defined, deployed, and verified end-to-end green runs (manual + automated 07:00 AM schedule) of my daily 5-task Serverless Databricks Lakeflow Job with a **Data Quality Gate** | [`Step 1 - Databricks Scheduled Job/job_definition.json`](./Step%201%20-%20Databricks%20Scheduled%20Job/job_definition.json), [`deploy_job.sh`](./Step%201%20-%20Databricks%20Scheduled%20Job/deploy_job.sh), [`images/p7_step1_databricks_job_dag.png`](./images/p7_step1_databricks_job_dag.png) |

---

## Journal

### Step 1 — Daily Scheduled 5-Task Serverless Databricks Job
- **Why:** Manually clicking "Run all" in 5 notebooks does not scale in production. By orchestrating all 5 notebooks as one **DAG (Directed Acyclic Graph)** in Databricks Lakeflow Jobs (running daily at **07:00 Europe/Madrid** on **Serverless `STANDARD` compute**), my entire Medallion pipeline refreshes automatically with built-in retries (`max_retries: 1`) and a **Data Quality Gate**:
  ```mermaid
  flowchart LR
      T1["01_bronze_ingest"] --> T2["02_silver_transform"]
      T2 --> T3["03_gold_star_schema"]
      T3 --> T4["04_data_quality_gate (12 checks)"]
      T4 -->|ALL_SUCCESS| T5["05_match_engine"]
  ```
- **Why the Data Quality Gate matters:** Task 4 (`04_data_quality_gate`) runs all 12 automated quality checks and raises an error if ANY check fails — preventing bad data from ever reaching Task 5 (`05_match_engine`) or the SwipeHire app!
- **Check:** Verified **3 consecutive end-to-end green runs** across all 5 tasks on Serverless compute (~5m 14s–5m 50s each) — including the **automated daily 07:00 AM scheduled run** (`By scheduler` — `Succeeded`)! Part 7 is complete!

### Screenshot — Completed 5-Task Serverless Pipeline Runs (Manual + Scheduled)

![Part 7 - Step 1: 5-Task Serverless Databricks Job Runs (All Succeeded)](./images/p7_step1_databricks_job_dag.png)
