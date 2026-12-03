# Part 1 — Setup and Ingestion

**Goal of this part:** set up all my tools (Databricks, the Databricks CLI, Docker, NiFi), create the Bronze / Silver / Gold layers in Databricks, and build the NiFi flows that download raw job postings from 4 APIs and upload them to Databricks.

**Status:** ✅ Complete (Steps 1–9 all verified!)

## Where is everything in this part?

| Step | What I did                                                                                                                          | Folder / file                                                                                                                                                                                                               |
| :--- | :---------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | Checked my Databricks workspace                                                                                                     | *(no files, only notes below)*                                                                                                                                                                                            |
| 2    | Installed the Databricks CLI and logged in                                                                                          | *(no files, installed in `~/.local/bin`, profile `job-market`)*                                                                                                                                                       |
| 3    | Created the Bronze / Silver / Gold schemas and the raw files volume                                                                 | [`Step 3 - Databricks Layers/01_create_layers.sql`](./Step%203%20-%20Databricks%20Layers/01_create_layers.sql)                                                                                                               |
| 4    | Started Docker Desktop                                                                                                              | *(no files, only notes below)*                                                                                                                                                                                            |
| 5    | Started a separate NiFi for this project                                                                                            | [`Step 5 - NiFi Docker Setup/`](./Step%205%20-%20NiFi%20Docker%20Setup) (`docker-compose.yml`, `.env.example`, `data/`)                                                                                                |
| 6    | Tested the APIs and selected the 4 sources (dropped Remotive)                                                                       | *(no files, documented in Step 6 below)*                                                                                                                                                                                  |
| 7    | Built and ran the**Jobicy** ingestion flow in NiFi (83 raw jobs)                                                              | [`images/p1_step7_jobicy_flow.png`](./images/p1_step7_jobicy_flow.png) & `data/raw/jobicy/`                                                                                                                                |
| 8    | Cloned the flow for**RemoteOK**, **Arbeitnow**, and **Himalayas** (503 total raw jobs) + backed up NiFi flow JSON | [`Step 8 - NiFi Ingestion Flows/nifi_all_4_sources_flow.json`](./Step%208%20-%20NiFi%20Ingestion%20Flows/nifi_all_4_sources_flow.json) & [`images/p1_step8_nifi_all_4_sources.png`](./images/p1_step8_nifi_all_4_sources.png) |
| 9    | Upload all raw JSON files into Databricks Volume `workspace.jm_bronze.raw_files`                                                  | [`Step 9 - Upload Raw Files to Databricks/upload_raw_to_databricks.sh`](./Step%209%20-%20Upload%20Raw%20Files%20to%20Databricks/upload_raw_to_databricks.sh)                                                                 |

Screenshots for this part go in [`images/`](./images), named `p1_stepX_description.png`.

---

## Journal

### Step 1 — Check my Databricks workspace

I logged in to my Databricks Free Edition workspace (`https://dbc-9044289c-3f13.cloud.databricks.com`) and checked the left menu. I found **Compute → Apps**, the SQL Editor, Jobs & Pipelines and Dashboards, so I can build everything in this project. I also noticed a "Verify identity" badge that I need to complete so it does not block me when I deploy the app.

### Step 2 — Install the Databricks CLI and log in

- [ ] **Why:** the CLI lets me upload files from my Mac to Databricks and check my work from the terminal.
- [ ] **How I did it:**
  ```bash
  # I create the folder where I keep my personal command line tools
  mkdir -p ~/.local/bin
  # I download the official Databricks CLI for Apple Silicon Macs from GitHub
  curl -L -o /tmp/databricks_cli.zip https://github.com/databricks/cli/releases/download/v1.28.0/databricks_cli_1.28.0_darwin_arm64.zip
  # I unzip only the "databricks" program into my tools folder
  unzip -o /tmp/databricks_cli.zip databricks -d ~/.local/bin
  # I make the program executable
  chmod +x ~/.local/bin/databricks
  # I log in with my browser (OAuth); I named the profile "job-market"
  ~/.local/bin/databricks auth login --host https://dbc-9044289c-3f13.cloud.databricks.com
  ```
- [ ] **Problem I found at login:** the first time I copied a partial URL from the terminal and got `Missing client_id parameter`. I stopped the command with `Ctrl + C`, ran it again, entered the profile name `job-market`, and the browser opened automatically on the authorization page.
- [ ] **Check:** `databricks auth profiles` shows the profile `job-market` as valid, and the catalogs `workspace`, `samples` and `system` are visible.

### Step 3 — Create the Bronze / Silver / Gold layers

- **Why:** I organise my data in three layers (a "medallion" architecture). **Bronze** keeps the raw data untouched, **Silver** holds the cleaned data, and **Gold** holds the final tables for the dashboard and the app. I also create a **volume**, a folder inside Databricks for files, where I will upload the raw JSON files from NiFi.
- **Where:** Databricks → **SQL Editor** (left menu) → new query → **Run all**.
- **Script:** [`01_create_layers.sql`](./Step%203%20-%20Databricks%20Layers/01_create_layers.sql)
- **How I did it:** in the SQL Editor I created a new query, renamed it `Part 1 - Step 3 - Create layers`, attached it to the **Serverless Starter Warehouse** (the only SQL warehouse on Free Edition, 2X-Small) and clicked **Run all**.
- **Check:** the output table showed `jm_bronze`, `jm_silver` and `jm_gold`. I also checked from my terminal with the CLI (`databricks schemas list workspace` and `databricks volumes list workspace jm_bronze`): the three schemas and the volume exist.

| What I created | Full name                         | Purpose                                          |
| :------------- | :-------------------------------- | :----------------------------------------------- |
| Schema         | `workspace.jm_bronze`           | Raw data, exactly as received                    |
| Schema         | `workspace.jm_silver`           | Cleaned and standardised data                    |
| Schema         | `workspace.jm_gold`             | Final tables for the dashboard and the app       |
| Volume         | `workspace.jm_bronze.raw_files` | Folder for the raw JSON files uploaded from NiFi |

### Step 4 — Start Docker Desktop

- **Why:** NiFi runs inside a Docker container, so Docker Desktop (the engine that runs containers) must be running first.
- **How:** I opened Docker Desktop and waited until it showed *Engine running*. I checked it from the terminal with `docker info` (server 29.9.1).

### Step 5 — Start a separate NiFi for this project

- **Why:** I want this project to have its own NiFi. NiFi will use **port 8444** and the `nifi-jobmarket` as container name.
- **Files:** in [`Step 5 - NiFi Docker Setup/`](./Step%205%20-%20NiFi%20Docker%20Setup):
  - `docker-compose.yml`: describes the NiFi container (image, port 8444, login from `.env`, shared data folder, persistent state volume).
  - `.env`: my NiFi username and password (ignored by Git).
  - `.env.example`: a template without secrets, safe to commit.
  - `data/raw` and `data/landing`: the shared folder (see below).
- **Shared folder:** `data/` on my Mac is mounted as `/opt/nifi/nifi-current/data` inside the container, so the raw files NiFi writes to `data/raw` appear on my Mac in `Step 5 - NiFi Docker Setup/data/raw`.
- **How I started it:**
  ```bash
  # I go to the folder with my project's docker-compose.yml
  cd "Part 1 - Setup and Ingestion/Step 5 - NiFi Docker Setup"
  # I start NiFi in the background (-d = detached)
  docker compose up -d
  ```
- **Check:** `docker ps` shows `nifi-jobmarket` as *Up* on port 8444, the logs say `Started Server on https://0.0.0.0:8444/nifi`, and `https://localhost:8444/nifi/` answers with HTTP 200.

### Reorganisation (Step 5b) — I split the project into Parts

I reorganised the project into one folder per **Part**, so I always know which files belong to which stage. Because the NiFi files moved, I stopped NiFi with `docker compose down`, moved the files, added `name: jobmarket-nifi` to the compose file (so Docker names stay the same wherever the folder is), and started NiFi again with `docker compose up -d`. This recreated the container, so I created the first Process Group again.

### Step 6 — Check the APIs and choose the sources

- **Why:** before building flows in NiFi, I tested what each API really returns, so I would not waste time on a bad source.
- **How:** I called each API with `curl` and measured how many jobs it returns and how many are data-related.
- **What I found:**

| Source    | Jobs returned                        | Data-related              | Notes                                                     |
| :-------- | :----------------------------------- | :------------------------ | :-------------------------------------------------------- |
| Himalayas | 119,093 in total (cursor pagination) | filterable                | Remote-only, has salary, seniority, timezone and category |
| Jobicy    | 83 with `industry=data-science`    | all                       | Structured salary and job level, simple single call       |
| RemoteOK  | 100                                  | about 6                   | Tags and salary, needs a visible link back                |
| Arbeitnow | 300 per page                         | about 14 (only 16 remote) | Mostly on-site European jobs                              |
| Remotive  | only 15                              | 1                         | Ignores category and search filters, max 4 calls per day  |

- **Decisions:**
  1. I **dropped Remotive**, because it is too small and its filters do not work.
  2. I start with **Jobicy** because it is the simplest call and all its jobs are data-related, so it is a good one to learn NiFi's `InvokeHTTP` processor.
  3. I will add Himalayas, RemoteOK and Arbeitnow next.
  4. I want **remote, hybrid and on-site** jobs with a filter, so I will create a `work_mode` column in Silver. Adzuna may be added later for more on-site and hybrid jobs.
- **NiFi:** I created the Process Group `Part 1 - Ingestion - Remotive` first, and renamed it to `Part 1 - Ingestion - Jobicy` after this decision.

### Step 7 — Build and run the Jobicy ingestion flow in NiFi

- **Why:** Jobicy is my simplest API (a single `GET` call that returns data-science and data engineering jobs with structured salary and level fields), so I built it first as a clean template that I can copy for the other 3 sources.
- **Process Group:** `Part 1 - Ingestion - Jobicy`
- **Processors and configuration (4-processor pattern):**
  1. **`GenerateFlowFile`** *(trigger)*: `Run Schedule = 1 hour`, `File Size = 0B` — creates an empty trigger FlowFile once an hour so NiFi does not spam the API. Connected to `InvokeHTTP` on **`success`**.
  2. **`InvokeHTTP`** *(API call)*: `HTTP Method = GET`, `HTTP URL = https://jobicy.com/api/jobs?count=100&industry=data-science` (Jobicy's newer unified endpoint). Auto-terminated `Original`, `Retry`, `No Retry`, and `Failure`; connected **`Response`** to `UpdateAttribute`.
  3. **`UpdateAttribute`** *(file naming)*: added dynamic property `filename = jobicy_${now():format('yyyy-MM-dd_HHmmss')}.json` so every snapshot gets a clear, timestamped name instead of a random UUID. Connected to `PutFile` on **`success`**.
  4. **`PutFile`** *(save to disk)*: `Directory = /opt/nifi/nifi-current/data/raw/jobicy`, `Conflict Resolution Strategy = replace`, `Create Missing Directories = true`. Auto-terminated `success` and `failure`.
- **Checks & result:**
  - Started the Process Group, saw 1 FlowFile (614.47 KB) move cleanly through all 4 processors, then stopped all 4 processors.
  - Verified the output file on my Mac: `Step 5 - NiFi Docker Setup/data/raw/jobicy/jobicy_2026-11-30_120203.json` (629,219 bytes, **83 valid JSON job postings**, e.g. *Senior Data Engineer - Data Infra* at Dandy, 133,600–167,000 CAD).
  - Note: on my first try I accidentally placed `GenerateFlowFile` on the root canvas outside the Process Group and missed checking `Retry` on `InvokeHTTP` — verifying the flow caught both immediately before running!

![Part 1 - Step 7: Jobicy Ingestion Flow in NiFi](./images/p1_step7_jobicy_flow.png)

### Step 8 — Clone the NiFi flow for RemoteOK, Arbeitnow, and Himalayas

- **Why:** Instead of rebuilding 4 processors from scratch for each source, I cloned my working `Part 1 - Ingestion - Jobicy` Process Group 3 times on the main `NiFi Flow` canvas and updated only 3 properties (`HTTP URL`, `filename`, and `Directory`) per source. This keeps my ingestion architecture modular, clean, and easy to extend.
- **All 4 NiFi Process Groups & raw snapshots verified:**

| Process Group                      | API Endpoint (`InvokeHTTP`)                                      | Output Subfolder (`PutFile`)                | Snapshot Verified on Disk                      | Jobs Downloaded |
| :--------------------------------- | :----------------------------------------------------------------- | :-------------------------------------------- | :--------------------------------------------- | --------------: |
| `Part 1 - Ingestion - Jobicy`    | `https://jobicy.com/api/jobs?count=100&industry=data-science`    | `/opt/nifi/nifi-current/data/raw/jobicy`    | `jobicy_2026-11-30_120203.json` (629 KB)     |              83 |
| `Part 1 - Ingestion - RemoteOK`  | `https://remoteok.com/api`                                       | `/opt/nifi/nifi-current/data/raw/remoteok`  | `remoteok_2026-11-30_121107.json` (866 KB)   |             100 |
| `Part 1 - Ingestion - Arbeitnow` | `https://www.arbeitnow.com/api/job-board-api`                    | `/opt/nifi/nifi-current/data/raw/arbeitnow` | `arbeitnow_2026-11-30_121528.json` (1.75 MB) |             300 |
| `Part 1 - Ingestion - Himalayas` | `https://himalayas.app/jobs/api/search?q=data%20engineer&page=1` | `/opt/nifi/nifi-current/data/raw/himalayas` | `himalayas_2026-11-30_123048.json` (143 KB)  |              20 |
| **Total**                    | **4 live APIs (remote, hybrid & on-site)**                   | —                                            | **4 timestamped JSON files**             |   **503** |

- **Backup:** I exported the full NiFi flow definition (`flow.json.gz` from inside the container, formatted cleanly as JSON) to [`Step 8 - NiFi Ingestion Flows/nifi_all_4_sources_flow.json`](./Step%208%20-%20NiFi%20Ingestion%20Flows/nifi_all_4_sources_flow.json) so my NiFi design is version-controlled in Git and can never be lost if Docker restarts.

![Part 1 - Step 8: All 4 NiFi Ingestion Process Groups](./images/p1_step8_nifi_all_4_sources.png)

### Step 9 — Upload raw JSON files to Databricks Volume

- **Why:** Because Databricks Free Edition blocks arbitrary outbound internet calls, NiFi runs locally on my Mac to fetch the 4 APIs. To bridge local storage to Databricks, I wrote a reusable Bash script that uploads all 4 source folders into my Unity Catalog Volume (`/Volumes/workspace/jm_bronze/raw_files/<source>/`) using the Databricks CLI (`job-market` profile).
- **Script:** [`Step 9 - Upload Raw Files to Databricks/upload_raw_to_databricks.sh`](./Step%209%20-%20Upload%20Raw%20Files%20to%20Databricks/upload_raw_to_databricks.sh)
- **How I ran it:**
  ```bash
  bash "/Users/rosi/Documents/IronHack Course /Week 09 - Final Project_Job Market for Data Engineers/Part 1 - Setup and Ingestion/Step 9 - Upload Raw Files to Databricks/upload_raw_to_databricks.sh"
  ```
- **Check:** Verified with `databricks fs ls` that all 4 folders (`arbeitnow`, `himalayas`, `jobicy`, `remoteok`) and all 4 timestamped JSON snapshots (503 total raw jobs) exist inside `dbfs:/Volumes/workspace/jm_bronze/raw_files/`. Part 1 is complete!

---

## Future Improvements

- **Automated Hourly Upload & Local Disk Cleanup:** Right now, NiFi saves timestamped JSON snapshots to my Mac on an hourly schedule, and I run `upload_raw_to_databricks.sh` manually to upload them to `workspace.jm_bronze.raw_files`. As a next improvement, I would automate this handoff (for example, via a scheduled `cron` / `launchd` job on my Mac, or by installing the Linux Databricks CLI inside a custom NiFi Docker image) so that each newly downloaded JSON file is uploaded automatically to the Unity Catalog Volume and **deleted from local disk only after confirming a successful upload** — preventing an infinite buildup of old JSON files on my hard drive.
