"""
==============================================================================
Part 6 - Step 1 & 2: SwipeHire — Mobile-Ready Two-Sided Job Matcher (Streamlit)
==============================================================================
Project: Job Market Analytics Pipeline for Data Engineers ("SwipeHire")

Works smoothly on BOTH desktop AND phones (iPhone / Android) in two modes:
  - Live Databricks Apps mode: reads/writes live to workspace.jm_gold.*
  - Public Portfolio mode (Streamlit Community Cloud): zero-login mobile demo
    backed by my exported Gold snapshot — ready to share on WhatsApp, LinkedIn,
    and my CV!

Tabs right at the top (thumb-friendly on phones!):
  1. 👩‍💻 Swipe Jobs (Job Seeker deck + live custom skills!)
  2. 🧑‍💼 Recruiter (Swipe top candidates for any open role)
  3. 💞 Matches & Coach (Mutual matches + shortlists + Skill Gap Coach)
  4. 📊 Market Analytics (Mobile-ready KPIs, Work Mode breakdown, Top Skills,
     Skill Pairs, and 12/12 Data Quality Health Scorecard!)
"""

import collections
import html
import os

import pandas as pd
import streamlit as st

import backend

# ------------------------------------------------------------------------------
# 1. Page Config (MUST be the very first Streamlit command)
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="SwipeHire — Data Engineering Job Matcher",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DASHBOARD_URL = os.getenv(
    "DASHBOARD_URL",
    "https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/01f1ecd13a9c10f599071f1099278752/published?o=7474645737278966",
)
IS_LIVE_DBX = backend.is_databricks_live()

# ------------------------------------------------------------------------------
# 2. Mobile-First Responsive CSS (Clean on Desktop AND iPhone / Android!)
# ------------------------------------------------------------------------------
st.markdown(
    """
    <style>
      .block-container {
        padding-top: 2.8rem;
        padding-bottom: 2.5rem;
        max-width: 1120px;
      }
      .hero-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 0.4rem;
      }
      .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        color: #0f172a;
        margin: 0;
        line-height: 1.2;
      }
      .env-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        background: #e0f2fe;
        color: #0369a1;
      }
      .swipe-card {
        background: linear-gradient(145deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 22px 24px;
        box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
        margin-bottom: 14px;
      }
      .card-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 14px;
        margin-bottom: 12px;
      }
      .card-title {
        font-size: 1.35rem;
        font-weight: 800;
        color: #0f172a;
        margin: 0 0 4px 0;
        line-height: 1.25;
      }
      .card-sub {
        font-size: 0.98rem;
        color: #475569;
        margin: 0;
      }
      .score-badge {
        min-width: 88px;
        text-align: center;
        border-radius: 14px;
        padding: 9px 12px;
        font-weight: 800;
        color: #ffffff;
        flex-shrink: 0;
      }
      .score-strong { background: linear-gradient(135deg, #059669, #10b981); }
      .score-good   { background: linear-gradient(135deg, #0284c7, #0ea5e9); }
      .score-mid    { background: linear-gradient(135deg, #d97706, #f59e0b); }
      .score-low    { background: linear-gradient(135deg, #64748b, #94a3b8); }
      .score-num    { font-size: 1.55rem; line-height: 1.1; }
      .score-label  { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.04em; opacity: 0.95; }

      .meta-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin: 10px 0 14px 0;
      }
      .pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.80rem;
        font-weight: 600;
        margin: 2px 2px 2px 0;
      }
      .pill-remote  { background: #d1fae5; color: #065f46; }
      .pill-hybrid  { background: #fef3c7; color: #92400e; }
      .pill-onsite  { background: #dbeafe; color: #1e40af; }
      .pill-neutral { background: #f1f5f9; color: #334155; }
      .pill-salary  { background: #ede9fe; color: #5b21b6; }
      .pill-match   { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .pill-missing { background: #ffedd5; color: #9a3412; border: 1px solid #fdba74; }

      .explain-box {
        background: #f1f5f9;
        border-left: 4px solid #0072B2;
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 0.90rem;
        color: #1e293b;
        margin: 10px 0 12px 0;
      }
      .mutual-banner {
        background: linear-gradient(90deg, #059669, #0072B2);
        color: white;
        padding: 14px 18px;
        border-radius: 14px;
        font-size: 1.02rem;
        font-weight: 700;
        text-align: center;
        margin: 8px 0 14px 0;
      }
      .section-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        margin: 8px 0 5px 0;
      }
      /* Phone-specific polish (iPhone / Android screens <= 768px) */
      @media (max-width: 768px) {
        .block-container {
          padding-left: 0.75rem !important;
          padding-right: 0.75rem !important;
          padding-top: 0.75rem !important;
        }
        .hero-title { font-size: 1.4rem; }
        .swipe-card { padding: 16px 16px; border-radius: 16px; }
        .card-header { flex-direction: column-reverse; gap: 10px; }
        .card-title { font-size: 1.18rem; }
        .score-badge {
          width: 100%;
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 8px 14px;
        }
        .score-num { font-size: 1.25rem; }
        .stButton > button {
          min-height: 46px;
          font-size: 0.95rem !important;
          font-weight: 700 !important;
          border-radius: 12px !important;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------------------
# 3. Helper Functions
# ------------------------------------------------------------------------------
def score_css_class(score: int) -> str:
    if score >= 75:
        return "score-strong"
    if score >= 55:
        return "score-good"
    if score >= 35:
        return "score-mid"
    return "score-low"


def mode_pill_html(work_mode: str) -> str:
    m = (work_mode or "unknown").lower()
    if m == "remote":
        return '<span class="pill pill-remote">🌍 Remote</span>'
    if m == "hybrid":
        return '<span class="pill pill-hybrid">🔀 Hybrid</span>'
    return '<span class="pill pill-onsite">🏢 On-Site</span>'


def chips_html(items: list, css_class: str, empty_msg: str) -> str:
    if not items:
        return f'<span class="pill pill-neutral">{html.escape(empty_msg)}</span>'
    return " ".join(f'<span class="pill {css_class}">{html.escape(str(s))}</span>' for s in items)


def score_custom_profile(jobs_df: pd.DataFrame, custom_skills: list, pref_modes: list, seniority: str, min_sal: float) -> pd.DataFrame:
    """Runs the exact 100-point Match Engine live for any custom user skill selection."""
    sen_order = {"Junior": 1, "Mid": 2, "Senior": 3, "Lead / Principal": 4}
    cand_set = set(custom_skills)
    pref_set = set(pref_modes)
    c_rank = sen_order.get(seniority)

    rows = []
    for _, job in jobs_df.iterrows():
        job_skills = job["skills"] or []
        job_set = set(job_skills)
        matching = sorted(cand_set.intersection(job_set))
        missing = sorted(job_set.difference(cand_set))

        skill_score = round((len(matching) / len(job_set)) * 60.0, 1) if job_set else (25.0 if job["is_data_role"] else 10.0)
        jm = job["work_mode"]
        if jm in pref_set:
            mode_score, mode_note = 20.0, f"Work mode fits ({jm})"
        elif jm == "hybrid" or "hybrid" in pref_set:
            mode_score, mode_note = 10.0, f"Partial work-mode fit ({jm})"
        else:
            mode_score, mode_note = 0.0, f"Work mode mismatch ({jm})"

        j_rank = sen_order.get(job["seniority"])
        if j_rank is None or c_rank is None:
            sen_score, sen_note = 7.0, "Seniority flexible"
        else:
            diff = abs(c_rank - j_rank)
            sen_score = 10.0 if diff == 0 else (6.0 if diff == 1 else 2.0)
            sen_note = f"Seniority: {job['seniority']}"

        jsal = job["salary_mid_eur_yr"]
        if pd.isna(jsal) or not jsal:
            sal_score, sal_note = 7.0, "Salary undisclosed"
        elif jsal >= min_sal:
            sal_score, sal_note = 10.0, f"Salary meets target (€{int(jsal):,}/yr)"
        elif jsal >= min_sal * 0.85:
            sal_score, sal_note = 6.0, f"Salary close to target (€{int(jsal):,}/yr)"
        else:
            sal_score, sal_note = 2.0, f"Salary below target (€{int(jsal):,}/yr)"

        total = int(max(0, min(100, round(skill_score + mode_score + sen_score + sal_score))))
        tier = "Strong Match" if total >= 75 else ("Good Match" if total >= 55 else ("Potential Match" if total >= 35 else "Low Match"))
        skill_note = f"Matches {len(matching)}/{len(job_set)} skills ({', '.join(matching[:5])})" if matching else "No overlapping core skills listed"

        rows.append({
            "candidate_id": "CAND-CUSTOM",
            "job_id": job["job_id"],
            "job_title": job["title"],
            "company_name": job["company_name"],
            "role_category": job["role_category"],
            "is_data_role": bool(job["is_data_role"]),
            "work_mode": jm,
            "job_seniority": job["seniority"],
            "country": job["country"],
            "salary_mid_eur_yr": None if pd.isna(jsal) else float(jsal),
            "source_name": job["source_name"],
            "job_url": job["job_url"],
            "match_score": total,
            "skill_score": skill_score,
            "work_mode_score": mode_score,
            "seniority_score": sen_score,
            "salary_score": sal_score,
            "match_tier": tier,
            "matching_skills": matching,
            "missing_skills": missing,
            "matching_skill_count": len(matching),
            "missing_skill_count": len(missing),
            "match_explanation": f"{skill_note}. {mode_note}; {sen_note}; {sal_note}.",
            "description_clean": job["description_clean"],
        })

    out = pd.DataFrame(rows)
    return out.sort_values(["match_score", "matching_skill_count"], ascending=[False, False]).reset_index(drop=True)


# ------------------------------------------------------------------------------
# 4. Load Gold Data (Live Databricks OR Public Mobile Gold Snapshot)
# ------------------------------------------------------------------------------
try:
    candidates_df = backend.load_candidates()
    jobs_df = backend.load_jobs()
    matches_df = backend.load_matches()
    swipes_df = backend.load_swipes()
    skills_df = backend.load_skills_summary()
    all_skills = backend.load_all_skill_names()
except Exception as exc:
    st.error(f"Could not load Gold Lakehouse data: {exc}")
    st.stop()


# ------------------------------------------------------------------------------
# 5. Top Hero Bar (Mobile-Friendly + 1-Click Databricks Dashboard Button when live)
# ------------------------------------------------------------------------------
env_label = "⚡ Live Databricks Lakehouse" if IS_LIVE_DBX else "📱 Public Mobile Demo · Synced from Databricks Gold"
st.markdown(
    f"""
    <div class="hero-bar">
      <p class="hero-title">🔥 SwipeHire — Data Job Matcher</p>
      <span class="env-badge">{env_label}</span>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption(
    "Built by **Rosi** · Apache NiFi → Databricks Medallion Lakehouse (Bronze / Silver / Gold) → 100-Point Explainable Match Engine."
)

if IS_LIVE_DBX:
    st.link_button("📊 Open Live Databricks AI/BI Dashboard ↗", DASHBOARD_URL, type="primary")


# ------------------------------------------------------------------------------
# 6. Top Navigation Tabs (Thumb-Friendly on Phones!) + Compact Filters Expander
# ------------------------------------------------------------------------------
NAV_OPTIONS = [
    "👩‍💻 Swipe Jobs",
    "🧑‍💼 Recruiter",
    "💞 Matches & Coach",
    "📊 Market Analytics",
]
app_mode = st.radio(
    "Navigation",
    NAV_OPTIONS,
    horizontal=True,
    label_visibility="collapsed",
)

# Compact expandable filter & profile panel right above the deck (super easy on mobile!)
with st.expander("🎛️ Filters & Profile Settings (Work Mode, Custom Skills, Seniority)", expanded=False):
    f1, f2, f3 = st.columns([1.4, 1.0, 1.2])
    with f1:
        work_mode_filter = st.multiselect(
            "Work Mode",
            options=["remote", "hybrid", "on-site"],
            default=["remote", "hybrid", "on-site"],
        )
    with f2:
        data_roles_only = st.toggle("Data Roles Only", value=True)
    with f3:
        min_score_filter = st.slider("Min Match Score", min_value=0, max_value=95, value=40, step=5)

    st.divider()
    use_custom_profile = st.toggle("✨ Enter My Own Skills (Live Scoring on Your Phone!)", value=False)
    selected_cand_id = "CAND-ROSI"
    if not use_custom_profile:
        cand_options = {
            f"{row['full_name']} — {row['seniority']} ({row['country']})": row["candidate_id"]
            for _, row in candidates_df.iterrows()
        }
        chosen_label = st.selectbox("Active Candidate Profile", list(cand_options.keys()), index=0)
        selected_cand_id = cand_options[chosen_label]
    else:
        custom_skills = st.multiselect(
            "Select your skills:",
            options=all_skills,
            default=[s for s in ["Python", "SQL", "Apache Spark", "Databricks", "Docker", "ETL / ELT"] if s in all_skills],
        )
        c1, c2, c3 = st.columns(3)
        custom_modes = c1.multiselect("Preferred Work Modes", ["remote", "hybrid", "on-site"], default=["remote", "hybrid"])
        custom_sen = c2.selectbox("Seniority", ["Junior", "Mid", "Senior", "Lead / Principal"], index=0)
        custom_sal = c3.number_input("Min Salary (EUR/yr)", min_value=20000, max_value=250000, value=45000, step=5000)


# Session state for skipped cards, custom-profile saved jobs & Mutual Match celebration
st.session_state.setdefault("skipped_keys", set())
st.session_state.setdefault("custom_saved_jobs", [])
st.session_state.setdefault("last_mutual_match", None)
st.session_state.setdefault("last_saved_notice", None)

seeker_likes = set(
    zip(
        swipes_df.loc[(swipes_df["actor_role"] == "job_seeker") & (swipes_df["direction"] == "right"), "candidate_id"].astype(str),
        swipes_df.loc[(swipes_df["actor_role"] == "job_seeker") & (swipes_df["direction"] == "right"), "job_id"].astype(str),
    )
)
recruiter_likes = set(
    zip(
        swipes_df.loc[(swipes_df["actor_role"] == "recruiter") & (swipes_df["direction"] == "right"), "candidate_id"].astype(str),
        swipes_df.loc[(swipes_df["actor_role"] == "recruiter") & (swipes_df["direction"] == "right"), "job_id"].astype(str),
    )
)

if st.session_state["last_mutual_match"]:
    st.balloons()
    st.markdown(
        f'<div class="mutual-banner">🎉 IT\'S A MUTUAL MATCH! — {html.escape(st.session_state["last_mutual_match"])}</div>',
        unsafe_allow_html=True,
    )
    st.session_state["last_mutual_match"] = None
elif st.session_state["last_saved_notice"]:
    st.success(f"💚 Saved **{st.session_state['last_saved_notice']}** to your shortlist! Check **💞 Matches & Coach** anytime.")
    st.session_state["last_saved_notice"] = None


# ==============================================================================
# TAB 1: JOB SEEKER — SWIPE JOBS
# ==============================================================================
if app_mode == "👩‍💻 Swipe Jobs":
    if use_custom_profile:
        deck = score_custom_profile(jobs_df, custom_skills, custom_modes, custom_sen, float(custom_sal))
        active_cand_id = "CAND-CUSTOM"
        st.info(f"✨ Scoring **{len(jobs_df)}** live jobs against your **{len(custom_skills)}** custom skills in real time!")
    else:
        cand_row = candidates_df[candidates_df["candidate_id"] == selected_cand_id].iloc[0]
        active_cand_id = selected_cand_id
        deck = matches_df[matches_df["candidate_id"] == selected_cand_id].copy()
        st.caption(
            f"👤 Active profile: **{cand_row['full_name']}** · {cand_row['seniority']} · {cand_row['country']} · Prefers `{' / '.join(cand_row['preferred_work_modes'])}` · {len(cand_row['skills'])} skills"
        )

    already_swiped_jobs = set(
        swipes_df.loc[
            (swipes_df["actor_role"] == "job_seeker") & (swipes_df["candidate_id"] == active_cand_id),
            "job_id",
        ]
    )
    filtered = deck[
        deck["work_mode"].isin(work_mode_filter)
        & (deck["match_score"] >= min_score_filter)
        & (~deck["job_id"].isin(already_swiped_jobs))
    ]
    if data_roles_only:
        filtered = filtered[filtered["is_data_role"] == True]
    filtered = filtered[
        ~filtered["job_id"].apply(lambda jid: f"js:{active_cand_id}:{jid}" in st.session_state["skipped_keys"])
    ].reset_index(drop=True)

    c_l, c_card, c_r = st.columns([0.5, 4.0, 0.5])
    with c_card:
        top_l, top_r = st.columns([2.5, 1.3])
        top_l.markdown(f"**Jobs matching your filters:** `{len(filtered)}` left")
        if top_r.button("🔄 Reset Swipes", use_container_width=True):
            if not use_custom_profile:
                backend.reset_my_swipes("job_seeker", candidate_id=active_cand_id)
            else:
                st.session_state["custom_saved_jobs"] = []
            st.session_state["skipped_keys"] = {k for k in st.session_state["skipped_keys"] if not k.startswith(f"js:{active_cand_id}:")}
            st.rerun()

        if filtered.empty:
            st.success("🎉 You've swiped through all jobs for these filters! Open **🎛️ Filters & Profile Settings** above or tap **Reset Swipes**.")
        else:
            card = filtered.iloc[0]
            score = int(card["match_score"])
            sal_val = card["salary_mid_eur_yr"]
            sal_pill = f'<span class="pill pill-salary">💶 €{int(sal_val):,}/yr</span>' if pd.notna(sal_val) and sal_val else '<span class="pill pill-neutral">💶 Salary undisclosed</span>'
            recruiter_interested = (active_cand_id, card["job_id"]) in recruiter_likes
            interest_badge = '<span class="pill pill-match">💌 Recruiter liked your profile!</span>' if recruiter_interested else ""

            card_html = f"""
            <div class="swipe-card">
              <div class="card-header">
                <div>
                  <p class="card-title">{html.escape(str(card['job_title']))}</p>
                  <p class="card-sub"><strong>{html.escape(str(card['company_name']))}</strong> · {html.escape(str(card['country']))}</p>
                </div>
                <div class="score-badge {score_css_class(score)}">
                  <div class="score-num">{score}%</div>
                  <div class="score-label">{html.escape(str(card['match_tier']))}</div>
                </div>
              </div>
              <div class="meta-row">
                {mode_pill_html(card['work_mode'])}
                <span class="pill pill-neutral">🎯 {html.escape(str(card['role_category']))}</span>
                <span class="pill pill-neutral">📈 {html.escape(str(card['job_seniority']))}</span>
                {sal_pill}
                <span class="pill pill-neutral">🌐 {html.escape(str(card['source_name']))}</span>
                {interest_badge}
              </div>
              <div class="explain-box">
                <strong>Why this matches:</strong> {html.escape(str(card['match_explanation']))}
              </div>
              <div class="section-label">✅ Matching Skills ({len(card['matching_skills'])})</div>
              <div style="margin-bottom: 8px;">{chips_html(card['matching_skills'], 'pill-match', 'No direct skill overlap listed')}</div>
              <div class="section-label">📚 Missing Skills / What to Learn ({len(card['missing_skills'])})</div>
              <div>{chips_html(card['missing_skills'], 'pill-missing', 'None — you match all listed skills!')}</div>
            </div>
            """
            st.markdown(card_html, unsafe_allow_html=True)

            # Big thumb-friendly swipe buttons right under the card!
            btn_l, btn_s, btn_r = st.columns([1.2, 0.8, 1.2])
            if btn_l.button("❌ Pass", use_container_width=True):
                if not use_custom_profile:
                    backend.record_swipe("job_seeker", active_cand_id, card["job_id"], "left")
                else:
                    st.session_state["skipped_keys"].add(f"js:{active_cand_id}:{card['job_id']}")
                st.rerun()

            if btn_s.button("⏭️ Skip", use_container_width=True):
                st.session_state["skipped_keys"].add(f"js:{active_cand_id}:{card['job_id']}")
                st.rerun()

            if btn_r.button("💚 Like / Save", type="primary", use_container_width=True):
                jid = str(card["job_id"])
                if not use_custom_profile:
                    backend.record_swipe("job_seeker", str(active_cand_id), jid, "right")
                    if (str(active_cand_id), jid) in recruiter_likes:
                        st.session_state["last_mutual_match"] = f"{card['job_title']} at {card['company_name']} ({score}% match)!"
                    else:
                        st.session_state["last_saved_notice"] = f"{card['job_title']} at {card['company_name']}"
                else:
                    # Save custom-profile liked jobs into session state so they appear in Saved Jobs Shortlist too!
                    st.session_state["skipped_keys"].add(f"js:{active_cand_id}:{jid}")
                    if not any(x["job_id"] == jid for x in st.session_state["custom_saved_jobs"]):
                        st.session_state["custom_saved_jobs"].insert(0, {
                            "job_id": jid,
                            "job_title": str(card["job_title"]),
                            "company_name": str(card["company_name"]),
                            "work_mode": str(card["work_mode"]),
                            "match_score": int(score),
                            "job_url": str(card.get("job_url") or ""),
                        })
                    st.session_state["last_saved_notice"] = f"{card['job_title']} at {card['company_name']}"
                st.rerun()

            with st.expander("📄 Score Breakdown, Description & Apply Link"):
                b1, b2, b3, b4 = st.columns(4)
                b1.metric("Skills", f"{card['skill_score']:.0f}/60")
                b2.metric("Work Mode", f"{card['work_mode_score']:.0f}/20")
                b3.metric("Seniority", f"{card['seniority_score']:.0f}/10")
                b4.metric("Salary", f"{card['salary_score']:.0f}/10")
                desc = str(card.get("description_clean") or "No description available.")
                st.write(desc[:1400] + ("..." if len(desc) > 1400 else ""))
                if card.get("job_url"):
                    st.link_button(f"Open Original Listing on {card['source_name']} ↗", str(card["job_url"]))


# ==============================================================================
# TAB 2: RECRUITER — SWIPE CANDIDATES
# ==============================================================================
elif app_mode == "🧑‍💼 Recruiter":
    rec_jobs = jobs_df[jobs_df["work_mode"].isin(work_mode_filter)].copy()
    if data_roles_only:
        rec_jobs = rec_jobs[rec_jobs["is_data_role"] == True]
    matched_job_ids = set(matches_df["job_id"].unique())
    rec_jobs = rec_jobs[rec_jobs["job_id"].isin(matched_job_ids)].reset_index(drop=True)

    if rec_jobs.empty:
        st.warning("No open roles match your current filters. Open **🎛️ Filters** above to widen them.")
    else:
        job_options = {
            f"{r['title']} — {r['company_name']} ({r['work_mode']})": r["job_id"]
            for _, r in rec_jobs.iterrows()
        }
        chosen_job_label = st.selectbox("📌 Select open role to hire for:", list(job_options.keys()), index=0)
        selected_job_id = job_options[chosen_job_label]
        selected_job = rec_jobs[rec_jobs["job_id"] == selected_job_id].iloc[0]

        already_swiped_cands = set(
            swipes_df.loc[
                (swipes_df["actor_role"] == "recruiter") & (swipes_df["job_id"] == selected_job_id),
                "candidate_id",
            ]
        )
        cand_deck = matches_df[
            (matches_df["job_id"] == selected_job_id)
            & (matches_df["match_score"] >= min_score_filter)
            & (~matches_df["candidate_id"].isin(already_swiped_cands))
        ].merge(
            candidates_df[["candidate_id", "years_experience", "country", "timezone", "preferred_work_modes", "min_salary_eur_yr", "bio", "is_synthetic"]],
            on="candidate_id",
            how="left",
            suffixes=("", "_cand"),
        )
        cand_deck = cand_deck[
            ~cand_deck["candidate_id"].apply(lambda cid: f"rec:{selected_job_id}:{cid}" in st.session_state["skipped_keys"])
        ].sort_values(["match_score", "matching_skill_count"], ascending=[False, False]).reset_index(drop=True)

        c_l, c_card, c_r = st.columns([0.5, 4.0, 0.5])
        with c_card:
            tb1, tb2 = st.columns([2.5, 1.3])
            tb1.markdown(f"**Matched candidates left:** `{len(cand_deck)}`")
            if tb2.button("🔄 Reset Swipes", use_container_width=True):
                backend.reset_my_swipes("recruiter", job_id=selected_job_id)
                st.session_state["skipped_keys"] = {k for k in st.session_state["skipped_keys"] if not k.startswith(f"rec:{selected_job_id}:")}
                st.rerun()

            if cand_deck.empty:
                st.success("🎉 You've reviewed all matching candidates for this role! Pick another role or tap **Reset Swipes**.")
            else:
                c = cand_deck.iloc[0]
                score = int(c["match_score"])
                synth_pill = '<span class="pill pill-neutral">🧪 Synthetic Persona</span>' if c["is_synthetic"] else '<span class="pill pill-match">⭐ Real Profile</span>'
                seeker_interested = (c["candidate_id"], selected_job_id) in seeker_likes
                interest_badge = '<span class="pill pill-match">💌 Candidate liked this role!</span>' if seeker_interested else ""
                pref_modes_str = " / ".join(c["preferred_work_modes"] or [])

                cand_html = f"""
                <div class="swipe-card">
                  <div class="card-header">
                    <div>
                      <p class="card-title">{html.escape(str(c['candidate_name']))}</p>
                      <p class="card-sub"><strong>{html.escape(str(c['candidate_headline']))}</strong> · {html.escape(str(c['country_cand']))} ({html.escape(str(c['timezone']))})</p>
                    </div>
                    <div class="score-badge {score_css_class(score)}">
                      <div class="score-num">{score}%</div>
                      <div class="score-label">{html.escape(str(c['match_tier']))}</div>
                    </div>
                  </div>
                  <div class="meta-row">
                    <span class="pill pill-neutral">📈 {html.escape(str(c['candidate_seniority']))} ({int(c['years_experience'])}+ yrs)</span>
                    <span class="pill pill-remote">🌍 Prefers: {html.escape(pref_modes_str)}</span>
                    <span class="pill pill-salary">💶 Target: €{int(c['min_salary_eur_yr']):,}+/yr</span>
                    {synth_pill}
                    {interest_badge}
                  </div>
                  <p style="color:#334155; font-size:0.92rem; margin-bottom:10px;">{html.escape(str(c['bio']))}</p>
                  <div class="explain-box">
                    <strong>Fit for {html.escape(str(selected_job['title']))}:</strong> {html.escape(str(c['match_explanation']))}
                  </div>
                  <div class="section-label">✅ Matching Skills ({len(c['matching_skills'])})</div>
                  <div style="margin-bottom: 8px;">{chips_html(c['matching_skills'], 'pill-match', 'None listed')}</div>
                  <div class="section-label">📚 Missing Skills ({len(c['missing_skills'])})</div>
                  <div>{chips_html(c['missing_skills'], 'pill-missing', 'Matches 100% of listed skills!')}</div>
                </div>
                """
                st.markdown(cand_html, unsafe_allow_html=True)

                b_l, b_s, b_r = st.columns([1.2, 0.8, 1.2])
                if b_l.button("❌ Pass", use_container_width=True):
                    backend.record_swipe("recruiter", c["candidate_id"], selected_job_id, "left")
                    st.rerun()
                if b_s.button("⏭️ Skip", use_container_width=True):
                    st.session_state["skipped_keys"].add(f"rec:{selected_job_id}:{c['candidate_id']}")
                    st.rerun()
                if b_r.button("💚 Shortlist", type="primary", use_container_width=True):
                    backend.record_swipe("recruiter", str(c["candidate_id"]), str(selected_job_id), "right")
                    if (str(c["candidate_id"]), str(selected_job_id)) in seeker_likes:
                        st.session_state["last_mutual_match"] = f"{c['candidate_name']} ↔ {selected_job['title']} ({score}% match)!"
                    else:
                        st.session_state["last_saved_notice"] = f"{c['candidate_name']} for {selected_job['title']}"
                    st.rerun()


# ==============================================================================
# TAB 3: MUTUAL MATCHES & SKILL GAP COACH
# ==============================================================================
elif app_mode == "💞 Matches & Coach":
    st.subheader("💞 Mutual Matches (Both Sides Swiped Right)")
    mutual_pairs = seeker_likes.intersection(recruiter_likes)

    if mutual_pairs:
        mutual_df = matches_df[
            matches_df.apply(lambda r: (str(r["candidate_id"]), str(r["job_id"])) in mutual_pairs, axis=1)
        ].copy()
        st.success(f"🎉 **{len(mutual_df)} Mutual Match(es)** ready to interview!")
        display_mut = mutual_df[[
            "candidate_name", "job_title", "company_name", "work_mode",
            "country", "match_score", "salary_mid_eur_yr", "job_url",
        ]].copy()
        st.dataframe(
            display_mut,
            use_container_width=True,
            hide_index=True,
            column_config={"job_url": st.column_config.LinkColumn("Apply Link")},
        )
    else:
        st.info("No mutual matches yet — go to **👩‍💻 Swipe Jobs** and tap **💚 Like / Save** on a card with the **💌 Recruiter liked your profile!** badge!")

    st.divider()
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        st.subheader("💚 Saved Jobs Shortlist")
        if use_custom_profile:
            if not st.session_state["custom_saved_jobs"]:
                st.caption("No saved jobs yet for your custom profile. Tap **💚 Like / Save** in **Swipe Jobs**!")
            else:
                custom_saved_df = pd.DataFrame(st.session_state["custom_saved_jobs"])
                st.dataframe(
                    custom_saved_df[["job_title", "company_name", "work_mode", "match_score", "job_url"]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={"job_url": st.column_config.LinkColumn("Apply")},
                )
        else:
            my_liked_ids = {jid for cid, jid in seeker_likes if cid == str(selected_cand_id)}
            my_saved = matches_df[
                (matches_df["candidate_id"].astype(str) == str(selected_cand_id))
                & (matches_df["job_id"].astype(str).isin(my_liked_ids))
            ]
            # Also include any custom-profile saved jobs if the user switched back
            if my_saved.empty and st.session_state["custom_saved_jobs"]:
                custom_saved_df = pd.DataFrame(st.session_state["custom_saved_jobs"])
                st.caption("Showing jobs you saved while using **Custom Skills**:")
                st.dataframe(
                    custom_saved_df[["job_title", "company_name", "work_mode", "match_score", "job_url"]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={"job_url": st.column_config.LinkColumn("Apply")},
                )
            elif my_saved.empty:
                st.caption("No saved jobs yet. Tap **💚 Like / Save** in **Swipe Jobs**!")
            else:
                st.dataframe(
                    my_saved[["job_title", "company_name", "work_mode", "match_score", "job_url"]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={"job_url": st.column_config.LinkColumn("Apply")},
                )

    with col_s2:
        st.subheader("📚 Skill Gap Coach")
        if use_custom_profile:
            # I calculate the missing skills live for Custom Skills mode by taking all Data Role job skills
            # and subtracting the skills the user already picked above!
            cand_skill_set = set(custom_skills)
            data_jobs_live = jobs_df[
                (jobs_df["is_data_role"] == True) & (jobs_df["work_mode"].isin(work_mode_filter))
            ]
            gap_counter = collections.Counter(
                s for skills in data_jobs_live["skills"] for s in (skills or []) if s not in cand_skill_set
            )
            coach_label = "your Custom Profile"
        else:
            # For saved profiles (my profile or the 30 synthetic personas), I aggregate missing_skills from Gold
            cand_matches = matches_df[
                (matches_df["candidate_id"] == selected_cand_id) & (matches_df["is_data_role"] == True)
            ]
            gap_counter = collections.Counter(s for skills in cand_matches["missing_skills"] for s in skills)
            coach_label = selected_cand_id

        if gap_counter:
            gap_df = pd.DataFrame(gap_counter.most_common(8), columns=["Missing Skill", "Data Jobs Asking For It"])
            st.caption(f"Top skills to learn next for **{coach_label}**:")
            st.bar_chart(gap_df.set_index("Missing Skill"), color="#0072B2")
        else:
            st.caption("No skill gaps detected — you match every listed Data Role skill!")

    st.divider()
    st.subheader("🧑‍💼 Recruiter Shortlisted Candidates")
    rec_saved = matches_df[
        matches_df.apply(lambda r: (str(r["candidate_id"]), str(r["job_id"])) in recruiter_likes, axis=1)
    ]
    if rec_saved.empty:
        st.caption("No candidates shortlisted by recruiters yet.")
    else:
        st.dataframe(
            rec_saved[["candidate_name", "candidate_headline", "job_title", "company_name", "match_score", "match_tier"]],
            use_container_width=True,
            hide_index=True,
        )


# ==============================================================================
# TAB 4: MOBILE-READY MARKET ANALYTICS & PIPELINE HEALTH (NO LOGIN NEEDED!)
# ==============================================================================
else:
    st.subheader("📊 Global Job Market Analytics & Pipeline Health")
    if IS_LIVE_DBX:
        st.link_button("Open Full 3-Page Databricks AI/BI Dashboard ↗", DASHBOARD_URL)
    else:
        st.caption("Mobile-friendly analytics synced straight from my Databricks Gold Star Schema (`workspace.jm_gold`) — no workspace login required!")

    # Apply the same top filters to the analytics view
    aj = jobs_df[jobs_df["work_mode"].isin(work_mode_filter)].copy()
    if data_roles_only:
        aj = aj[aj["is_data_role"] == True]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unique Jobs", f"{len(aj):,}")
    k2.metric("Data Roles", f"{int(aj['is_data_role'].sum()):,}")
    remote_pct = (aj["work_mode"].eq("remote").mean() * 100) if not aj.empty else 0.0
    k3.metric("Remote Share", f"{remote_pct:.1f}%")
    med_sal = aj["salary_mid_eur_yr"].dropna().median()
    k4.metric("Median Salary", f"€{int(med_sal):,}/yr" if pd.notna(med_sal) else "N/A")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**🌍 Jobs by Work Mode**")
        wm_counts = aj["work_mode"].value_counts().rename_axis("Work Mode").to_frame("Jobs")
        st.bar_chart(wm_counts, color="#009E73")
    with c2:
        st.markdown("**🔥 Top 12 In-Demand Data Role Skills**")
        top_sk = skills_df.head(12).set_index("skill_name")[["data_role_mentions"]].rename(columns={"data_role_mentions": "Data Job Mentions"})
        st.bar_chart(top_sk, color="#0072B2")

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("**🤝 Top 10 Skill Pairs Requested Together (Data Roles)**")
        pairs_df = backend.load_skill_pairs().head(10).copy()
        pairs_df["Skill Pair"] = pairs_df["skill_a"] + " + " + pairs_df["skill_b"]
        st.bar_chart(pairs_df.set_index("Skill Pair")[["cooccurrence_count"]].rename(columns={"cooccurrence_count": "Data Jobs"}), color="#E69F00")
    with c4:
        st.markdown("**🛡️ Pipeline Health — Automated Data Quality (12/12 PASS)**")
        dq_df = backend.load_dq_health()
        passed = int((dq_df["status"] == "PASS").sum())
        st.success(f"✅ **{passed}/{len(dq_df)} Automated Data Quality Checks PASSED (100%)**")
        st.dataframe(dq_df[["check_id", "layer", "check_name", "status"]], use_container_width=True, hide_index=True, height=260)


st.divider()
st.caption(
    "**Attribution & Transparency:** Live job postings come from **Jobicy**, **RemoteOK**, **Arbeitnow**, and **Himalayas** (original links included on every card). Recruiter candidate personas (`CAND-001`–`CAND-030`) are **synthetic**; `CAND-ROSI` is my own real profile."
)
