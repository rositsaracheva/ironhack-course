# Part 5 — Match Engine (*SwipeHire* Brain)

**Goal of this part:** generate candidate profiles (my own real Data Engineer profile + 30 diverse, transparently labeled synthetic personas) and build an explainable **100-point two-sided Match Engine** in Databricks that ranks the best jobs for every job seeker and the best candidates for every recruiter.

**Status:** ✅ Complete & Verified!

## Where is everything in this part?

| Step | What I did | Folder / file |
| :--- | :--- | :--- |
| 1 | Generated `dim_candidate` (31 profiles), ran the 100-point Match Engine (`fact_job_candidate_match`, 1,860 ranked matches), and created `app_swipes` | [`Step 1 - Candidates and Match Engine/01_candidates_and_match_engine.py`](./Step%201%20-%20Candidates%20and%20Match%20Engine/01_candidates_and_match_engine.py) & [`images/p5_step1_match_tiers.png`](./images/p5_step1_match_tiers.png) |

Screenshots for this part go in [`images/`](./images), named `p5_stepX_description.png`.

---

## Journal

### Step 1 — Candidate Profiles & 100-Point Explainable Match Engine
- **Why:** To make **SwipeHire** work for both sides without touching any real personal data, I created 31 candidate profiles in `workspace.jm_gold.dim_candidate`: my own profile (`CAND-ROSI`, `is_synthetic = false`) plus 30 reproducible synthetic personas (`CAND-001`–`CAND-030`, `is_synthetic = true`, fixed seed `42`).
- **Transparent scoring formula (easy to explain to both recruiters and job seekers):**
  - **60% Skill Overlap:** fraction of the job's required skills that the candidate already has
  - **20% Work Mode Compatibility:** exact match (`20`), partial hybrid flexibility (`10`), or mismatch (`0`) across `remote` / `hybrid` / `on-site`
  - **10% Seniority Alignment:** exact level (`10`), 1 tier apart (`6`), or stretch (`2`)
  - **10% Salary Fit:** normalised annual EUR salary vs candidate's minimum target
- **Explainability:** every match stores `matching_skills`, `missing_skills` (actionable skill gap!), `match_tier` (`Strong Match`, `Good Match`, `Potential Match`, `Low Match`), and a human-readable `match_explanation`.
- **Notebook:** [`Step 1 - Candidates and Match Engine/01_candidates_and_match_engine.py`](./Step%201%20-%20Candidates%20and%20Match%20Engine/01_candidates_and_match_engine.py) — imported into Databricks at `/Users/rosisaracheva@gmail.com/Job_Market_Project/Part 5 - Step 1 - Candidates and Match Engine` and run on Serverless compute.
- **Check:** Verified all 3 new Gold tables (`dim_candidate`, `fact_job_candidate_match`, `app_swipes`) exist in Unity Catalog, generating **1,860 ranked matches** (**496 Strong Matches** averaging 84.0/100, **1,276 Good Matches** averaging 65.3/100, and **88 Potential Matches** averaging 52.0/100). Part 5 is complete!

![Part 5 - Step 1: Match Engine Tier Distribution](./images/p5_step1_match_tiers.png)
