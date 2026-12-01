# Part 3 — Gold and Data Quality

**Goal of this part:** model my clean Silver tables into a **Kimball Star Schema** inside `workspace.jm_gold` (dimensions, fact table, skill bridge table, and pre-computed analytics marts) and build **automated data quality checks** that log pipeline health into a Gold table for the dashboard.

**Status:** ✅ Complete (Steps 1–2 both verified — Day 1 milestone complete! 🎉)

## Where is everything in this part?

| Step | What I did | Folder / file |
| :--- | :--- | :--- |
| 1 | Build the Gold Star Schema (`dim_company`, `dim_location`, `dim_skill`, `dim_date`, `fact_job_posting`, `bridge_job_skill`) + analytics marts (`agg_skill_demand`, `agg_skill_cooccurrence`) | [`Step 1 - Gold Star Schema/01_gold_star_schema.sql`](./Step%201%20-%20Gold%20Star%20Schema/01_gold_star_schema.sql) & [`images/p3_step1_gold_skill_cooccurrence.png`](./images/p3_step1_gold_skill_cooccurrence.png) |
| 2 | Run 12 automated Data Quality & Referential Integrity checks across Bronze, Silver, and Gold (`dq_pipeline_health` & `dq_layer_summary` — **12/12 PASS**) | [`Step 2 - Data Quality Checks/02_data_quality_checks.py`](./Step%202%20-%20Data%20Quality%20Checks/02_data_quality_checks.py) & [`images/p3_step2_dq_layer_summary.png`](./images/p3_step2_dq_layer_summary.png) |

Screenshots for this part go in [`images/`](./images), named `p3_stepX_description.png`.

---

## Journal

### Step 1 — Build the Gold Star Schema in Databricks SQL
- **Why:** Instead of pointing dashboards directly at flat raw tables, a Kimball Star Schema separates descriptive entities into **dimensions** (`dim_company`, `dim_location`, `dim_skill`, `dim_date`), puts job postings and numeric measures in a central **fact table** (`fact_job_posting`), and handles the many-to-many link between jobs and skills with a **bridge table** (`bridge_job_skill`). I also pre-compute two analytics marts (`agg_skill_demand` and `agg_skill_cooccurrence`) so my dashboard loads fast on the 2X-Small SQL Warehouse.
- **Notebook:** [`Step 1 - Gold Star Schema/01_gold_star_schema.sql`](./Step%201%20-%20Gold%20Star%20Schema/01_gold_star_schema.sql) — imported into Databricks at `/Users/rosisaracheva@gmail.com/Job_Market_Project/Part 3 - Step 1 - Gold Star Schema` and run on Serverless compute.
- **Check:** Verified all 8 managed Delta tables exist in `workspace.jm_gold`. Top skill pairs requested together in Data Roles include **Python + SQL (50)**, **ETL / ELT + Python (37)**, **Python + dbt (33)**, **Machine Learning + Python (30)**, **SQL + dbt (30)**, **LLMs / GenAI + Python (30)**, **AWS + Python (24)**, and **SQL + Snowflake (24)**.

![Part 3 - Step 1: Top 10 Skill Co-occurrence Pairs in Gold](./images/p3_step1_gold_skill_cooccurrence.png)

### Step 2 — Automated Data Quality Checks & Pipeline Health
- **Why:** A production-grade pipeline validates its own data after every run. My quality notebook executes 12 automated checks covering table completeness, primary/surrogate key uniqueness, not-null rules, `work_mode` domain validity, EUR salary bounds, star-schema referential integrity, and source URL attribution — and saves the scorecard into `workspace.jm_gold.dq_pipeline_health` and `workspace.jm_gold.dq_layer_summary` to power the **Pipeline Health** page of my dashboard.
- **Notebook:** [`Step 2 - Data Quality Checks/02_data_quality_checks.py`](./Step%202%20-%20Data%20Quality%20Checks/02_data_quality_checks.py) — imported into Databricks at `/Users/rosisaracheva@gmail.com/Job_Market_Project/Part 3 - Step 2 - Data Quality Checks` and run on Serverless compute.
- **Check:** **12/12 checks PASSED (`DQ-01` through `DQ-12`)!** Verified both `workspace.jm_gold.dq_pipeline_health` and `workspace.jm_gold.dq_layer_summary` exist as managed Delta tables in Unity Catalog (10 total Gold tables now live). Part 3 is complete!

![Part 3 - Step 2: Medallion Layer Row Counts & Automated DQ Verification (12/12 PASS)](./images/p3_step2_dq_layer_summary.png)
