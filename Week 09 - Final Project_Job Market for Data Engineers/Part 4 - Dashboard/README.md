# Part 4 — Dashboard (Databricks AI/BI Lakeview)

[![Open Live AI/BI Dashboard](https://img.shields.io/badge/📊_Open_Live_Dashboard-Databricks_AI%2FBI-0072B2?style=for-the-badge)](https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752/published?o=7474645737278966)
[![Open Draft in Editor](https://img.shields.io/badge/✏️_Open_Draft_Editor-Databricks-475569?style=for-the-badge)](https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752?o=7474645737278966)

**Goal of this part:** build and publish my fast first version of the analytics dashboard directly on top of my Gold Star Schema (`workspace.jm_gold`) using **Databricks AI/BI Dashboards** — including an interactive **Work Mode filter** (`remote` / `hybrid` / `on-site`), a **Role Scope filter** (`Data Roles` vs `Other Tech Roles`), a **Skills Radar**, a searchable **Job Explorer** with clickable source attribution links, and a **Pipeline Health & Data Quality** page!

**Status:** ✅ Complete & Published!

## Live Dashboard Links (Databricks Free Edition)

- **Dashboard ID:** `01f1ecd13a9c10f599071f1099278752`
- **Published URL:** `https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752/published?o=7474645737278966`
- **Draft URL:** `https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752?o=7474645737278966`

## Where is everything in this part?

| Step | What I did | Folder / file |
| :--- | :--- | :--- |
| 1 | Built, SQL-tested (5/5 queries passed), deployed, and published my 3-page Databricks AI/BI Dashboard | [`Step 1 - Databricks AIBI Dashboard/build_and_test_dashboard.py`](./Step%201%20-%20Databricks%20AIBI%20Dashboard/build_and_test_dashboard.py), [`job_market_dashboard.lvdash.json`](./Step%201%20-%20Databricks%20AIBI%20Dashboard/job_market_dashboard.lvdash.json), [`deploy_dashboard.sh`](./Step%201%20-%20Databricks%20AIBI%20Dashboard/deploy_dashboard.sh) |
| Screenshots | Verified all 3 pages + live Global Filters | [`images/`](./images) (`p4_step1_dashboard_filtered_demo.jpg`, `p4_step1_page2_skills_radar.jpg`, `p4_step1_page3_pipeline_health.jpg`) |

---

## Journal

### Step 1 — Build, Validate, and Deploy the 3-Page Databricks AI/BI Dashboard
- **Why:** Before building my custom SwipeHire matching app in Part 6, I deployed a governed, executive-ready Databricks AI/BI Dashboard directly over `workspace.jm_gold`. Every dataset query uses bare table names (`FROM fact_job_posting`) so the dashboard stays portable across catalogs and schemas, and I ran automated SQL validation against my Serverless Starter SQL Warehouse (`f385f8c8f120d20d`) before deploying.
- **Dashboard structure (3 content pages + 1 Global Filters sidebar):**
  - **Global Filters:** Work Mode (`remote`, `hybrid`, `on-site`), Role Scope (`Data Roles` vs `Other Tech Roles`), Seniority Level, and Job Source API — bound across both `ds_jobs` and `ds_job_skills` so every page updates together.
  - **Page 1 — Market Overview & Salaries:** 4 KPI cards (Total Unique Jobs, Data Roles, Remote Share %, Median Annual EUR Salary), Jobs by Work Mode pie chart, Jobs by Role Category & Work Mode stacked bar, Average Annual Salary by Seniority, and Top Hiring Countries & Regions.
  - **Page 2 — Skills Radar & Job Explorer:** Top 15 In-Demand Skills by Category, Top 15 Skill Co-occurrence Pairs in Data Roles (`Python + SQL`, `Python + dbt`, `LLMs / GenAI + Python`, etc.), Average EUR Salary by Top Skill, Unique Jobs by Source API & Work Mode, and a searchable Job Postings Explorer table with direct source attribution links.
  - **Page 3 — Pipeline Health & DQ:** Automated DQ Checks count (`12`), Checks Passed (`12`), DQ Pass Rate (`100%`), Medallion Architecture row counts (Bronze → Silver → Gold), and the full 12-check Data Quality Scorecard.
- **Check:** Verified live deployment (`ACTIVE`), tested Global Filters interactively, and inspected all 3 pages. Part 4 is complete!

### Screenshots

#### Page 1 — Market Overview & Global Filters in Action
![Part 4 - Page 1: Market Overview & Global Filters](./images/p4_step1_dashboard_filtered_demo.jpg)

#### Page 2 — Skills Radar & Job Explorer
![Part 4 - Page 2: Skills Radar & Co-occurrence](./images/p4_step1_page2_skills_radar.jpg)

#### Page 3 — Pipeline Health & Automated Data Quality Observability
![Part 4 - Page 3: Pipeline Health & DQ Scorecard](./images/p4_step1_page3_pipeline_health.jpg)
