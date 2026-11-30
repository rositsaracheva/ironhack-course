# Job Market Analytics Pipeline for Data Engineers — "SwipeHire"

[![Launch SwipeHire App](https://img.shields.io/badge/🔥_Launch_SwipeHire_App-Databricks_Apps-E11D48?style=for-the-badge)](https://swipehire-job-market-7474645737278966.aws.databricksapps.com)
[![Open Live AI/BI Dashboard](https://img.shields.io/badge/📊_Open_Live_Dashboard-Databricks_AI%2FBI-0072B2?style=for-the-badge)](https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752/published?o=7474645737278966)
[![View Dashboard Screenshots](https://img.shields.io/badge/🖼️_Dashboard_Previews-Part_4_Gallery-009E73?style=for-the-badge)](./Part%204%20-%20Dashboard/README.md#screenshots)
![Pipeline Status](https://img.shields.io/badge/Data_Quality-12%2F12_PASS-10B981?style=for-the-badge)

This is my final project for the IronHack Data Engineering course. I am building an end-to-end data pipeline that collects **job postings worldwide (remote, hybrid, and on-site)**, cleans and models them, and then uses them in two ways:

1. **An analytics dashboard** that shows which skills, salaries, work modes, and companies are in demand for Data Engineers and related data roles.
2. **A "Tinder-style" matching app (SwipeHire)** where job seekers swipe through jobs (with a filter for remote, hybrid, or on-site) ranked by how well they match their skills, and recruiters swipe through candidates in the same way. It is a win-win for both sides.

> This main README is the **index** of the project. The detailed step-by-step journal (written in first person, with how I did each step and why) lives in the **README of each Part**.

---

## 1. Project map — one folder per Part

| Part | Folder | What happens here | Day | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | [Part 1 - Setup and Ingestion](./Part%201%20-%20Setup%20and%20Ingestion) | Databricks and Docker setup, Bronze/Silver/Gold schemas, NiFi flows that download raw jobs from 4 APIs + upload to Databricks Volume | Day 1 | ✅ Complete |
| 2 | [Part 2 - Bronze and Silver](./Part%202%20-%20Bronze%20and%20Silver) | Load raw files into Bronze tables, clean and deduplicate into Silver, extract skills & `work_mode` | Day 1 | ✅ Complete |
| 3 | [Part 3 - Gold and Data Quality](./Part%203%20-%20Gold%20and%20Data%20Quality) | Star schema in Gold (8 tables) and 12 automated data quality checks (`12/12 PASS`) | Day 1 | ✅ Complete |
| 4 | [Part 4 - Dashboard](./Part%204%20-%20Dashboard) | First version of the analytics dashboard (3-page Databricks AI/BI Dashboard, published live) | Day 2 | ✅ Complete |
| 5 | [Part 5 - Match Engine](./Part%205%20-%20Match%20Engine) | 31 candidate profiles (my profile + 30 synthetic) and 100-point explainable match engine (1,860 ranked pairs) | Day 2 | ✅ Complete |
| 6 | [Part 6 - SwipeHire App](./Part%206%20-%20SwipeHire%20App) | The Tinder-style swipe app for job seekers and recruiters (Databricks App) | Day 3 | 🟡 In progress |
| 7 | [Part 7 - Orchestration and Final Docs](./Part%207%20-%20Orchestration%20and%20Final%20Docs) | Scheduled jobs, final README, screenshots and demo | Day 3 | ⚪ Not started |

Inside each Part, files live in a folder named after the step (e.g. `Step 3 - Databricks Layers`), and the Part's own README has a table that says which file belongs to which step. Screenshots go in the `images/` folder of the Part.

## 2. Tools I am using and why

| Tool | What I use it for |
| :--- | :--- |
| **Apache NiFi (Docker)** | Calls the job APIs on a schedule and saves the raw JSON files. NiFi runs on my Mac because Databricks Free Edition cannot call arbitrary external APIs. |
| **Databricks (Free Edition)** | Stores the data in Bronze / Silver / Gold layers (Delta tables in Unity Catalog), runs the Spark / SQL transformations and hosts the dashboard and the app. |
| **Databricks CLI** | Lets me upload files and run Databricks commands from my terminal. |
| **Databricks AI/BI Dashboard** | My fast first version of the analytics dashboard. |
| **Databricks App (Streamlit)** | The final interactive swipe app for job seekers and recruiters. |

## 3. Data sources (free APIs)

I include **remote, hybrid and on-site** jobs, and the dashboard and the app have a **work mode filter** (`remote` / `hybrid` / `on-site`). Most APIs only tell me if a job is remote, so I derive a `work_mode` column in the Silver layer from the source fields and keywords in the job text (e.g. "hybrid", "remote").

| Source | What it gives me | Status |
| :--- | :--- | :--- |
| Jobicy | Remote data jobs with salary and job level (83 jobs with `industry=data-science`) | ✅ Chosen, first flow |
| Himalayas | Remote-only, 119k+ jobs, salary, seniority, timezone, cursor pagination | ✅ Chosen, main source |
| RemoteOK | Remote jobs with tags and salary (100 jobs, requires a visible link back) | ✅ Chosen |
| Arbeitnow | Mostly on-site and hybrid jobs in Europe, with a `remote` flag | ✅ Chosen |
| Adzuna (free key) | On-site and hybrid jobs by country | 🟡 To decide (needs a free API key) |
| Remotive | Only 15 jobs, ignores filters, max 4 calls per day | ❌ Dropped because it is too small to be useful |

I credit every source and link back to the original posting, as their terms ask. The candidate profiles for the recruiter side are **synthetic** (generated by me), because there is no public source of real candidate data and I do not want to use real people's data.

## 4. Architecture

```mermaid
flowchart LR
    A["4 job APIs"] --> B["NiFi (Docker on my Mac)"]
    B --> C["Raw JSON files (local)"]
    C --> D["Databricks volume: jm_bronze.raw_files"]
    D --> E["Bronze: raw tables"]
    E --> F["Silver: clean + skills + work_mode"]
    F --> G["Gold: star schema + match scores"]
    G --> H["AI/BI Dashboard"]
    G --> I["SwipeHire app"]
```

## 5. Naming convention (so everything stays organised)

| Thing | Convention | Example |
| :--- | :--- | :--- |
| Project folders | `Part N - Name` | `Part 1 - Setup and Ingestion` |
| Step folders inside a Part | `Step N - Name` | `Step 3 - Databricks Layers` |
| Files in code | number + short description | `01_create_layers.sql` |
| Screenshots | `pN_stepX_description.png` | `images/p1_step2_databricks_login_ok.png` |
| Databricks catalog | `workspace` (my own catalog) | `workspace` |
| Databricks schemas | `jm_` + layer name | `jm_bronze`, `jm_silver`, `jm_gold` |
| Databricks tables | source/content in lowercase with underscores | `jm_bronze.jobicy_jobs_raw` |
| Databricks queries and notebooks | `Part N - Step X - description` | `Part 1 - Step 3 - Create layers` |
| NiFi Process Groups | `Part N - description - source` | `Part 1 - Ingestion - Jobicy` |

## 6. Planning decisions (Part 0)

- **What I decided:** the topic (Job Market Analytics for Data Engineers), covering **remote, hybrid, and on-site jobs worldwide** with a work-mode filter, and adding a two-sided matching app on top of the analytics. I chose the "Professional" pipeline (NiFi → Bronze/Silver/Gold → star schema → data quality checks → scheduled jobs).
- **Time available:** 3 days. Day 1 is Parts 1–3, Day 2 is Parts 4–5, Day 3 is Parts 6–7.
- **Databricks Free Edition limits I had to plan around:** serverless compute only; outbound internet from Databricks is restricted to trusted domains (so NiFi does the API calls on my Mac); apps stop after 24 hours and need a manual restart; 1 small SQL warehouse; daily compute quota.
