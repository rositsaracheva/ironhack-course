# Part 2 — Bronze and Silver

**Goal of this part:** load the raw JSON files from my Databricks Volume into **Bronze Delta tables** (untouched, lossless, with lineage columns), and then parse, clean, deduplicate, normalise salaries, derive `work_mode` (`remote` / `hybrid` / `on-site`), and extract skills into **Silver Delta tables**.

**Status:** ✅ Complete (Steps 1–2 both verified!)

## Where is everything in this part?

| Step | What I did                                                                                                                                                                | Folder / file                                                                                                                                                                                                         |
| :--- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | Load all 4 raw JSON sources from Volume into 4 Bronze Delta tables (`workspace.jm_bronze.*_jobs_raw`, 503 total rows)                                                   | [`Step 1 - Bronze Ingestion/01_bronze_ingest.py`](./Step%201%20-%20Bronze%20Ingestion/01_bronze_ingest.py) & [`images/p2_step1_bronze_tables.png`](./images/p2_step1_bronze_tables.png)                                 |
| 2    | Parse, clean, deduplicate, derive `work_mode`, normalise salaries to EUR/year, and extract 50+ skills into Silver (`workspace.jm_silver.jobs_clean` & `job_skills`) | [`Step 2 - Silver Clean and Enrich/02_silver_transform.py`](./Step%202%20-%20Silver%20Clean%20and%20Enrich/02_silver_transform.py) & [`images/p2_step2_silver_top_skills.png`](./images/p2_step2_silver_top_skills.png) |

Screenshots for this part go in [`images/`](./images), named `p2_stepX_description.png`.

---

## Journal

### Step 1 — Load raw JSON files into Bronze Delta tables

- **Why:** In a Medallion architecture, Bronze is my raw, lossless landing layer inside Delta Lake. Each of the 4 APIs wraps its JSON differently (Jobicy and Himalayas use `{"jobs": [...]}`, Arbeitnow uses `{"data": [...]}`, and RemoteOK returns a top-level array whose first element is a legal notice). By storing each job posting as a raw JSON string (`raw_payload`) together with `source_name`, `source_job_id`, `source_file`, and `ingested_at`, my Bronze layer never breaks on schema changes and stays 100% replayable.
- **Notebook:** [`Step 1 - Bronze Ingestion/01_bronze_ingest.py`](./Step%201%20-%20Bronze%20Ingestion/01_bronze_ingest.py) — imported into Databricks at `/Users/rosisaracheva@gmail.com/Job_Market_Project/Part 2 - Step 1 - Bronze Ingest` and run on Serverless compute.
- **Check:** Verified all 4 managed Delta tables inside `workspace.jm_bronze` (503 total rows):
  - `workspace.jm_bronze.jobicy_jobs_raw`: **83 rows** (`jobicy_2026-11-30_120203.json`)
  - `workspace.jm_bronze.remoteok_jobs_raw`: **100 rows** (`remoteok_2026-11-30_121107.json`)
  - `workspace.jm_bronze.arbeitnow_jobs_raw`: **300 rows** (`arbeitnow_2026-11-30_121528.json`)
  - `workspace.jm_bronze.himalayas_jobs_raw`: **20 rows** (`himalayas_2026-11-30_123048.json`)

![Part 2 - Step 1: Bronze Delta Tables Verification](./images/p2_step1_bronze_tables.png)

### Step 2 — Clean, Deduplicate, and Enrich into Silver Delta tables

- **Why:** The Silver layer combines all 4 different API schemas into one clean, trustworthy dataset ready for Gold modeling and matching. Here I strip HTML from job descriptions, derive `work_mode` (`remote` / `hybrid` / `on-site`), classify `is_data_role` and `role_category`, normalise seniority and countries, convert hourly/monthly salaries and foreign currencies into annual EUR (`salary_mid_eur_yr`), extract 50+ curated Data Engineering & Tech skills using word-boundary regexes, and deduplicate postings.
- **Notebook:** [`Step 2 - Silver Clean and Enrich/02_silver_transform.py`](./Step%202%20-%20Silver%20Clean%20and%20Enrich/02_silver_transform.py) — imported into Databricks at `/Users/rosisaracheva@gmail.com/Job_Market_Project/Part 2 - Step 2 - Silver Clean and Enrich` and run on Serverless compute.
- **Check:** Verified both managed Delta tables exist in `workspace.jm_silver` (`jobs_clean` and `job_skills`). Top in-demand skills across Data Roles include **Python (70)**, **SQL (58)**, **LLMs / GenAI (49)**, **ETL / ELT (46)**, **Machine Learning (40)**, **dbt (36)**, **Data Modeling (30)**, **AWS (28)**, **Snowflake (27)**, **Apache Spark (24)**, and **Databricks (23)**! Part 2 is complete!

![Part 2 - Step 2: Top 15 In-Demand Data Role Skills in Silver](./images/p2_step2_silver_top_skills.png)
