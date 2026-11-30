# Part 6 — SwipeHire App (Databricks Apps + Public Mobile Mirror)

[![Try SwipeHire on Phone (Public, No Login)](https://img.shields.io/badge/📱_Try_SwipeHire_Public_App-No_Login_Needed-10B981?style=for-the-badge)](https://swipehire-rosi.streamlit.app)
[![Launch SwipeHire (Databricks)](https://img.shields.io/badge/🔥_Launch_SwipeHire-Databricks_Apps-E11D48?style=for-the-badge)](https://swipehire-job-market-7474645737278966.aws.databricksapps.com)
[![Open Live AI/BI Dashboard](https://img.shields.io/badge/📊_Open_Live_Dashboard-Databricks_AI%2FBI-0072B2?style=for-the-badge)](https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752/published?o=7474645737278966)

**Goal of this part:** turn my Gold Star Schema and 100-point Match Engine (`workspace.jm_gold`) into a **mobile-responsive, Tinder-style two-sided job matching app ("SwipeHire")** deployed live on **Databricks Apps** AND mirrored publicly (zero login!) on **Streamlit Community Cloud** so anyone can tap the link on their phone via WhatsApp, LinkedIn, or my CV!

**Status:** ✅ Complete & Verified (Live on BOTH Databricks Apps AND Public Mobile Link!)

## Where is everything in this part?

| Step | What I did | Folder / file |
| :--- | :--- | :--- |
| 1 | Built & deployed the mobile-responsive SwipeHire Streamlit app (`app.py`, `backend.py`, `app.yaml`, `requirements.txt`, `.streamlit/config.toml`, `deploy_app.sh`) | [`Step 1 - SwipeHire Streamlit App/`](./Step%201%20-%20SwipeHire%20Streamlit%20App) |
| 2 | Exported a lightweight Gold Lakehouse snapshot (`gold_snapshot/*.json`) for zero-login public phone sharing on Streamlit Community Cloud | [`Step 2 - Public Mobile Mirror/export_gold_snapshot.py`](./Step%202%20-%20Public%20Mobile%20Mirror/export_gold_snapshot.py) |

Screenshots for this part go in [`images/`](./images), named `p6_stepX_description.png`.

---

## Journal

### Step 1 — Build & Deploy SwipeHire on Databricks Apps
- **Why:** Dashboards show market trends, while **SwipeHire** solves the real human workflow for both sides: helping Data Engineering job seekers find matching roles across `remote`, `hybrid`, and `on-site` work modes (plus see their exact missing skills to learn next), and helping recruiters shortlist ranked candidates with transparent explanations.
- **App URL (Databricks SSO):** `https://swipehire-job-market-7474645737278966.aws.databricksapps.com`
- **4 Mobile-Ready Tabs:**
  1. **👩‍💻 Swipe Jobs:** Tinder-style card deck for my real profile (`CAND-ROSI`), any of the 30 synthetic profiles, OR live custom skills entered directly on the phone!
  2. **🧑‍💼 Recruiter:** Select any live open role and swipe through the highest-matching candidates.
  3. **💞 Matches & Coach:** Celebrates Mutual Matches (both sides swiped Right) with confetti, shows saved shortlists, and charts the top missing skills to learn next.
  4. **📊 Market Analytics:** Mobile-ready KPIs, Work Mode breakdown, Top 12 Data Role Skills, Top 10 Skill Pairs, and my 12/12 automated Data Quality scorecard (plus a 1-click button to the full 3-page Databricks AI/BI Dashboard!).
- **Security & Governance:** Uses `valueFrom: sql-warehouse` in `app.yaml`, automatic Databricks SDK `Config()` Service Principal auth, parameterized SQL write-back into `workspace.jm_gold.app_swipes`, and least-privilege Unity Catalog grants (`USE CATALOG`, `USE SCHEMA`, `SELECT` on `jm_gold`, `MODIFY` only on `app_swipes`).

### Step 2 — Mobile Optimization & Public Phone Link (Zero-Login Mirror)
- **Why:** Databricks Apps require workspace sign-in (SSO), so friends on WhatsApp and external recruiters cannot open the Databricks URL directly on their phones.
- **How I solved it cleanly:** I upgraded `backend.py` to **Dual-Mode** (automatically uses live Databricks SQL Warehouse when deployed in Databricks, and automatically falls back to my exported `gold_snapshot/*.json` + private per-visitor session state when hosted on Streamlit Community Cloud) and added responsive mobile CSS (`@media (max-width: 768px)`) with thumb-friendly navigation tabs and swipe buttons.
- **Export script:** [`Step 2 - Public Mobile Mirror/export_gold_snapshot.py`](./Step%202%20-%20Public%20Mobile%20Mirror/export_gold_snapshot.py)
- **Root launcher:** [`../../swipehire_app.py`](../../swipehire_app.py) — tiny 12-line launcher at the repo root so Streamlit Community Cloud installs cleanly without tripping on spaces in folder names.
- **Public Zero-Login Phone URL:** **`https://swipehire-rosi.streamlit.app`** (verified public with zero login — ready for WhatsApp, LinkedIn, and CV!).

### Screenshot — Live SwipeHire App

![Part 6: Live SwipeHire App](./images/p6_step2_swipehire_public_live.jpg)
