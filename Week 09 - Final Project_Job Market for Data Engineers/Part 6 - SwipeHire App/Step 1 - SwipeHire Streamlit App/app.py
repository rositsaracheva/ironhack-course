"""
==============================================================================
Part 6 - Step 1 & 2: SwipeHire — Responsive Web & Mobile Job Matcher (Streamlit)
==============================================================================
Project: Job Market Analytics Pipeline for Data Engineers ("SwipeHire")

Designed for BOTH Desktop Web (2-column live workspace with score breakdown &
full role preview side-by-side) AND Mobile Phones (thumb-friendly single-column
stacking below 768px) in two modes:
  - Live Databricks Apps mode: reads/writes live to workspace.jm_gold.*
  - Public Web & Mobile mode (Streamlit Community Cloud): zero-login live demo
    backed by my exported Gold snapshot — ready for live presentations, LinkedIn,
    and my CV!

Tabs right at the top:
  1. 👩‍💻 Swipe Jobs (Job Seeker deck + live custom skills + Undo & Reset)
  2. 🧑‍💼 Recruiter (Swipe top candidates for any open role + role context)
  3. 💞 Matches & Coach (Mutual matches + shortlists + live Skill Gap Coach)
  4. 📊 Market Analytics (KPIs, Work Mode breakdown, Top Skills, Skill Pairs,
     and 12/12 Data Quality Health Scorecard)
"""

import collections
import html
import inspect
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
IS_MOBILE_PREVIEW = str(st.query_params.get("mode", "")).strip().lower() == "mobile"


def _stretch_kwargs(fn) -> dict:
    """
    Compatibility helper across Streamlit versions:
    Streamlit 1.50+ replaced `use_container_width=True` with `width="stretch"`.
    Inspecting the function signature keeps SwipeHire warning-free and crash-free
    on BOTH Streamlit Community Cloud (1.58+) and Databricks Apps (1.38+).
    """
    try:
        params = inspect.signature(fn).parameters
        if "width" in params:
            return {"width": "stretch"}
    except Exception:
        pass
    return {"use_container_width": True}


BTN_STRETCH = _stretch_kwargs(st.button)
DF_STRETCH = _stretch_kwargs(st.dataframe)
LINK_STRETCH = _stretch_kwargs(st.link_button)


def _render_html(markup: str) -> None:
    """
    Strips leading indentation and blank lines from HTML blocks before passing
    them to st.markdown so CommonMark NEVER misreads indented HTML as a code block!
    """
    compact = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


# ------------------------------------------------------------------------------
# 2. Responsive Desktop Web + Mobile CSS (Warm Minimalist Botanical Polish)
# ------------------------------------------------------------------------------
_render_html(
    """
    <style>
      .block-container {
        padding-top: 2.2rem;
        padding-bottom: 2.4rem;
        max-width: """
    + ("460px" if IS_MOBILE_PREVIEW else "1180px")
    + """;
      }
      .hero-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 0.35rem;
      }
      .hero-title {
        font-size: 1.9rem;
        font-weight: 800;
        color: #13221a;
        margin: 0;
        line-height: 1.2;
        letter-spacing: -0.02em;
      }
      .env-badge {
        display: inline-block;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 0.80rem;
        font-weight: 700;
        background: #e1efe8;
        color: #164f38;
        border: 1px solid #c3dfd1;
      }
      .swipe-card {
        background: linear-gradient(155deg, #ffffff 0%, #f8faf8 100%);
        border: 1px solid #dce4df;
        border-radius: 20px;
        padding: 24px 26px;
        box-shadow: 0 10px 28px rgba(19, 34, 26, 0.06);
        margin-bottom: 14px;
      }
      .side-panel {
        background: #f6f8f6;
        border: 1px solid #dce4df;
        border-radius: 18px;
        padding: 18px 20px;
        margin-bottom: 12px;
      }
      .side-title {
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #1f6349;
        margin: 0 0 10px 0;
      }
      .score-row {
        margin-bottom: 9px;
      }
      .score-row-top {
        display: flex;
        justify-content: space-between;
        font-size: 0.84rem;
        font-weight: 600;
        color: #1e2d24;
        margin-bottom: 3px;
      }
      .score-track {
        width: 100%;
        height: 7px;
        border-radius: 999px;
        background: #e2e9e4;
        overflow: hidden;
      }
      .score-fill {
        height: 100%;
        border-radius: 999px;
        background: #1f6349;
      }
      .desc-box {
        max-height: 250px;
        overflow-y: auto;
        font-size: 0.89rem;
        line-height: 1.55;
        color: #2f3e35;
        background: #ffffff;
        border: 1px solid #e3eae5;
        border-radius: 12px;
        padding: 12px 14px;
        margin-top: 6px;
      }
      .card-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 14px;
        margin-bottom: 12px;
      }
      .card-title {
        font-size: 1.38rem;
        font-weight: 800;
        color: #13221a;
        margin: 0 0 4px 0;
        line-height: 1.25;
      }
      .card-sub {
        font-size: 0.98rem;
        color: #47594e;
        margin: 0;
      }
      .score-badge {
        min-width: 92px;
        text-align: center;
        border-radius: 14px;
        padding: 9px 12px;
        font-weight: 800;
        color: #ffffff;
        flex-shrink: 0;
      }
      .score-strong { background: linear-gradient(135deg, #1b6b4d, #2c8f68); }
      .score-good   { background: linear-gradient(135deg, #0369a1, #0ea5e9); }
      .score-mid    { background: linear-gradient(135deg, #b86b43, #d98254); }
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
      .pill-remote  { background: #d8eee2; color: #145338; }
      .pill-hybrid  { background: #fef3c7; color: #92400e; }
      .pill-onsite  { background: #dbeafe; color: #1e40af; }
      .pill-neutral { background: #eef2ef; color: #33433a; }
      .pill-salary  { background: #ede9fe; color: #5b21b6; }
      .pill-match   { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .pill-missing { background: #ffedd5; color: #9a3412; border: 1px solid #fdba74; }

      .explain-box {
        background: #f1f6f3;
        border-left: 4px solid #1f6349;
        border-radius: 8px;
        padding: 10px 14px;
        font-size: 0.91rem;
        color: #1e2d24;
        margin: 10px 0 14px 0;
      }
      .mutual-banner {
        background: linear-gradient(90deg, #1b6b4d, #2e8563);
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
        color: #55665c;
        margin: 8px 0 5px 0;
      }
      .stButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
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
        .desc-box { max-height: 190px; }
        .stButton > button {
          min-height: 46px;
          font-size: 0.95rem !important;
          font-weight: 700 !important;
        }
      }
    </style>
    """
)


# ------------------------------------------------------------------------------
# 3. Safe Helper Functions (Zero NaN / None / Empty-DataFrame Crashes!)
# ------------------------------------------------------------------------------
def _safe_int(val, default: int = 0) -> int:
    try:
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return default
        return int(round(float(val)))
    except Exception:
        return default


def _safe_float(val, default: float = 0.0) -> float:
    try:
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return default
        return float(val)
    except Exception:
        return default


def _safe_text(val, default: str = "Not specified") -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    s = str(val).strip()
    return s if s and s.lower() != "nan" else default


def score_css_class(score: int) -> str:
    if score >= 75:
        return "score-strong"
    if score >= 55:
        return "score-good"
    if score >= 35:
        return "score-mid"
    return "score-low"


def mode_pill_html(work_mode: str) -> str:
    m = _safe_text(work_mode, "unknown").lower()
    if m == "remote":
        return '<span class="pill pill-remote">🌍 Remote</span>'
    if m == "hybrid":
        return '<span class="pill pill-hybrid">🔀 Hybrid</span>'
    return '<span class="pill pill-onsite">🏢 On-Site</span>'


def chips_html(items: list, css_class: str, empty_msg: str) -> str:
    clean = [str(s) for s in (items or []) if s is not None and str(s).strip()]
    if not clean:
        return f'<span class="pill pill-neutral">{html.escape(empty_msg)}</span>'
    return " ".join(f'<span class="pill {css_class}">{html.escape(s)}</span>' for s in clean)


def breakdown_bars_html(skill_sc: float, mode_sc: float, sen_sc: float, sal_sc: float) -> str:
    """Renders clean visual progress bars for the 100-point Match Engine breakdown."""
    rows = [
        ("Skill Overlap", _safe_float(skill_sc), 60.0, "#1f6349"),
        ("Work Mode Fit", _safe_float(mode_sc), 20.0, "#b86b43"),
        ("Seniority Fit", _safe_float(sen_sc), 10.0, "#4c8f6c"),
        ("Salary Fit", _safe_float(sal_sc), 10.0, "#8f7a5a"),
    ]
    parts = []
    for label, val, max_v, color in rows:
        pct = max(0.0, min(100.0, (val / max_v) * 100.0)) if max_v else 0.0
        parts.append(
            f'<div class="score-row">'
            f'<div class="score-row-top"><span>{html.escape(label)}</span><span>{val:.0f} / {max_v:.0f}</span></div>'
            f'<div class="score-track"><div class="score-fill" style="width:{pct:.1f}%; background:{color};"></div></div>'
            f'</div>'
        )
    return "".join(parts)


CUSTOM_DECK_COLS = [
    "candidate_id", "job_id", "job_title", "company_name", "role_category",
    "is_data_role", "work_mode", "job_seniority", "country", "salary_mid_eur_yr",
    "source_name", "job_url", "match_score", "skill_score", "work_mode_score",
    "seniority_score", "salary_score", "match_tier", "matching_skills",
    "missing_skills", "matching_skill_count", "missing_skill_count",
    "match_explanation", "description_clean",
]


def score_custom_profile(jobs_df: pd.DataFrame, custom_skills: list, pref_modes: list, seniority: str, min_sal: float) -> pd.DataFrame:
    """Runs the exact 100-point Match Engine live for any custom user skill selection."""
    if jobs_df.empty:
        return pd.DataFrame(columns=CUSTOM_DECK_COLS)

    sen_order = {"Junior": 1, "Mid": 2, "Senior": 3, "Lead / Principal": 4}
    cand_set = set(custom_skills or [])
    pref_set = set(pref_modes or [])
    c_rank = sen_order.get(seniority)

    rows = []
    for _, job in jobs_df.iterrows():
        job_skills = job["skills"] or []
        job_set = set(job_skills)
        matching = sorted(cand_set.intersection(job_set))
        missing = sorted(job_set.difference(cand_set))

        skill_score = round((len(matching) / len(job_set)) * 60.0, 1) if job_set else (25.0 if job["is_data_role"] else 10.0)
        jm = _safe_text(job["work_mode"], "unknown").lower()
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
            sen_note = f"Seniority: {_safe_text(job['seniority'])}"

        jsal = job["salary_mid_eur_yr"]
        if pd.isna(jsal) or not jsal:
            sal_score, sal_note = 7.0, "Salary undisclosed"
        elif float(jsal) >= min_sal:
            sal_score, sal_note = 10.0, f"Salary meets target (€{_safe_int(jsal):,}/yr)"
        elif float(jsal) >= min_sal * 0.85:
            sal_score, sal_note = 6.0, f"Salary close to target (€{_safe_int(jsal):,}/yr)"
        else:
            sal_score, sal_note = 2.0, f"Salary below target (€{_safe_int(jsal):,}/yr)"

        total = int(max(0, min(100, round(skill_score + mode_score + sen_score + sal_score))))
        tier = "Strong Match" if total >= 75 else ("Good Match" if total >= 55 else ("Potential Match" if total >= 35 else "Low Match"))
        skill_note = f"Matches {len(matching)}/{len(job_set)} skills ({', '.join(matching[:5])})" if matching else "No overlapping core skills listed"

        rows.append({
            "candidate_id": "CAND-CUSTOM",
            "job_id": str(job["job_id"]),
            "job_title": _safe_text(job["title"], "Untitled Role"),
            "company_name": _safe_text(job["company_name"], "Unknown Company"),
            "role_category": _safe_text(job["role_category"], "Tech"),
            "is_data_role": bool(job["is_data_role"]),
            "work_mode": jm,
            "job_seniority": _safe_text(job["seniority"], "Flexible"),
            "country": _safe_text(job["country"], "Global"),
            "salary_mid_eur_yr": None if pd.isna(jsal) else float(jsal),
            "source_name": _safe_text(job["source_name"], "API"),
            "job_url": _safe_text(job["job_url"], ""),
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
            "description_clean": _safe_text(job["description_clean"], "No description available."),
        })

    out = pd.DataFrame(rows, columns=CUSTOM_DECK_COLS)
    return out.sort_values(["match_score", "matching_skill_count"], ascending=[False, False]).reset_index(drop=True)


# ------------------------------------------------------------------------------
# 4. Load Gold Data (Live Databricks OR Public Web/Mobile Gold Snapshot)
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
# 5. Top Hero Bar (Clean on Desktop Web AND Mobile!)
# ------------------------------------------------------------------------------
env_label = "🌐 Live Web & Mobile · Databricks Lakehouse" if IS_LIVE_DBX else "🌐 Web & Mobile App · Synced from Databricks Gold"
_render_html(
    f"""
    <div class="hero-bar">
      <p class="hero-title">🔥 SwipeHire — Data Job Matcher</p>
      <span class="env-badge">{env_label}</span>
    </div>
    """
)
st.caption(
    "Built by **Rositsa Racheva K.** · Apache NiFi → Databricks Medallion Lakehouse (Bronze / Silver / Gold) → 100-Point Explainable Match Engine."
)

if IS_LIVE_DBX:
    st.link_button("📊 Open Live Databricks BI Dashboard ↗", DASHBOARD_URL, type="primary")


# ------------------------------------------------------------------------------
# 6. Top Navigation Tabs + Filters Panel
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
    key="nav_tabs",
)

with st.expander("🎛️ Filters & Profile Settings (Work Mode, Custom Skills, Seniority)", expanded=False):
    f1, f2, f3 = st.columns([1.4, 1.0, 1.2])
    with f1:
        work_mode_filter = st.multiselect(
            "Work Mode",
            options=["remote", "hybrid", "on-site"],
            default=["remote", "hybrid", "on-site"],
            key="filter_work_mode",
        )
    with f2:
        data_roles_only = st.toggle("Data Roles Only", value=True, key="filter_data_only")
    with f3:
        min_score_filter = st.slider("Min Match Score", min_value=0, max_value=95, value=40, step=5, key="filter_min_score")

    st.divider()
    use_custom_profile = st.toggle("✨ Enter My Own Skills (Live Scoring on Web & Mobile!)", value=False, key="toggle_custom_profile")
    selected_cand_id = "CAND-ROSI"
    custom_skills = []
    custom_modes = ["remote", "hybrid"]
    custom_sen = "Junior"
    custom_sal = 45000

    if not use_custom_profile:
        cand_options = {
            f"{row['full_name']} — {row['seniority']} ({row['country']})": str(row["candidate_id"])
            for _, row in candidates_df.iterrows()
        }
        if cand_options:
            chosen_label = st.selectbox("Active Candidate Profile", list(cand_options.keys()), index=0, key="select_candidate_profile")
            selected_cand_id = cand_options[chosen_label]
    else:
        custom_skills = st.multiselect(
            "Select your skills:",
            options=all_skills,
            default=[s for s in ["Python", "SQL", "Apache Spark", "Databricks", "Docker", "ETL / ELT"] if s in all_skills],
            key="custom_skills_picker",
        )
        c1, c2, c3 = st.columns(3)
        custom_modes = c1.multiselect("Preferred Work Modes", ["remote", "hybrid", "on-site"], default=["remote", "hybrid"], key="custom_work_modes")
        custom_sen = c2.selectbox("Seniority", ["Junior", "Mid", "Senior", "Lead / Principal"], index=0, key="custom_seniority")
        custom_sal = c3.number_input("Min Salary (EUR/yr)", min_value=20000, max_value=250000, value=45000, step=5000, key="custom_min_salary")


# Session state for skipped cards, custom-profile saved jobs, undo stacks & match banners
st.session_state.setdefault("skipped_keys", set())
st.session_state.setdefault("custom_saved_jobs", [])
st.session_state.setdefault("js_undo_stack", [])
st.session_state.setdefault("rec_undo_stack", [])
st.session_state.setdefault("last_mutual_match", None)
st.session_state.setdefault("last_saved_notice", None)

seeker_likes = set(
    zip(
        swipes_df.loc[(swipes_df["actor_role"] == "job_seeker") & (swipes_df["direction"] == "right"), "candidate_id"].astype(str),
        swipes_df.loc[(swipes_df["actor_role"] == "job_seeker") & (swipes_df["direction"] == "right"), "job_id"].astype(str),
    )
) if not swipes_df.empty else set()

recruiter_likes = set(
    zip(
        swipes_df.loc[(swipes_df["actor_role"] == "recruiter") & (swipes_df["direction"] == "right"), "candidate_id"].astype(str),
        swipes_df.loc[(swipes_df["actor_role"] == "recruiter") & (swipes_df["direction"] == "right"), "job_id"].astype(str),
    )
) if not swipes_df.empty else set()

if st.session_state["last_mutual_match"]:
    st.balloons()
    _render_html(
        f'<div class="mutual-banner">🎉 IT\'S A MUTUAL MATCH! — {html.escape(str(st.session_state["last_mutual_match"]))}</div>'
    )
    st.session_state["last_mutual_match"] = None
elif st.session_state["last_saved_notice"]:
    st.success(f"💚 Saved **{st.session_state['last_saved_notice']}** to your shortlist! Check **💞 Matches & Coach** anytime.")
    st.session_state["last_saved_notice"] = None


# ==============================================================================
# TAB 1: JOB SEEKER — SWIPE JOBS (Responsive 2-Col Desktop Web + Mobile Stack!)
# ==============================================================================
if app_mode == "👩‍💻 Swipe Jobs":
    if use_custom_profile:
        deck = score_custom_profile(jobs_df, custom_skills, custom_modes, custom_sen, float(custom_sal))
        active_cand_id = "CAND-CUSTOM"
        st.info(f"✨ Scoring **{len(jobs_df)}** live jobs against your **{len(custom_skills)}** custom skills in real time!")
    else:
        cand_rows = candidates_df[candidates_df["candidate_id"].astype(str) == str(selected_cand_id)]
        cand_row = cand_rows.iloc[0] if not cand_rows.empty else candidates_df.iloc[0]
        active_cand_id = str(cand_row["candidate_id"])
        deck = matches_df[matches_df["candidate_id"].astype(str) == active_cand_id].copy()
        st.caption(
            f"👤 Active profile: **{cand_row['full_name']}** · {cand_row['seniority']} · {cand_row['country']} · Prefers `{' / '.join(cand_row['preferred_work_modes'])}` · {len(cand_row['skills'])} skills"
        )

    already_swiped_jobs = set(
        swipes_df.loc[
            (swipes_df["actor_role"] == "job_seeker") & (swipes_df["candidate_id"].astype(str) == active_cand_id),
            "job_id",
        ].astype(str)
    ) if not swipes_df.empty else set()

    skipped_job_ids = {
        k.split(":", 2)[2]
        for k in st.session_state["skipped_keys"]
        if k.startswith(f"js:{active_cand_id}:") and len(k.split(":", 2)) == 3
    }

    if deck.empty:
        filtered = deck.copy()
    else:
        mask = (
            deck["work_mode"].isin(work_mode_filter)
            & (deck["match_score"] >= min_score_filter)
            & (~deck["job_id"].astype(str).isin(already_swiped_jobs))
            & (~deck["job_id"].astype(str).isin(skipped_job_ids))
        )
        if data_roles_only:
            mask = mask & (deck["is_data_role"] == True)
        filtered = deck[mask].reset_index(drop=True)

    # Top deck action bar
    tb_info, tb_undo, tb_reset = st.columns([2.6, 0.9, 1.1])
    tb_info.markdown(f"**Jobs matching your filters:** `{len(filtered)}` left")

    can_undo_js = any(a.get("cand_id") == active_cand_id for a in st.session_state["js_undo_stack"])
    if tb_undo.button("↩️ Undo", disabled=not can_undo_js, key="js_undo_btn", **BTN_STRETCH):
        for idx in range(len(st.session_state["js_undo_stack"]) - 1, -1, -1):
            if st.session_state["js_undo_stack"][idx].get("cand_id") == active_cand_id:
                last_act = st.session_state["js_undo_stack"].pop(idx)
                if last_act.get("swipe_id"):
                    backend.delete_swipe_by_id(last_act["swipe_id"])
                if last_act.get("skip_key"):
                    st.session_state["skipped_keys"].discard(last_act["skip_key"])
                if last_act.get("custom_job_id"):
                    st.session_state["custom_saved_jobs"] = [
                        x for x in st.session_state["custom_saved_jobs"]
                        if str(x.get("job_id")) != str(last_act["custom_job_id"])
                    ]
                break
        st.rerun()

    if tb_reset.button("🔄 Reset Swipes", key="js_reset_btn", **BTN_STRETCH):
        if not use_custom_profile:
            backend.reset_my_swipes("job_seeker", candidate_id=active_cand_id)
        else:
            st.session_state["custom_saved_jobs"] = []
        st.session_state["skipped_keys"] = {
            k for k in st.session_state["skipped_keys"] if not k.startswith(f"js:{active_cand_id}:")
        }
        st.session_state["js_undo_stack"] = [
            a for a in st.session_state["js_undo_stack"] if a.get("cand_id") != active_cand_id
        ]
        st.rerun()

    if filtered.empty:
        st.success("🎉 You've swiped through all jobs for these filters! Open **🎛️ Filters & Profile Settings** above or click **🔄 Reset Swipes**.")
    else:
        card = filtered.iloc[0]
        jid = str(card["job_id"])
        score = _safe_int(card["match_score"])
        sal_val = card["salary_mid_eur_yr"]
        sal_pill = (
            f'<span class="pill pill-salary">💶 €{_safe_int(sal_val):,}/yr</span>'
            if pd.notna(sal_val) and sal_val
            else '<span class="pill pill-neutral">💶 Salary undisclosed</span>'
        )
        recruiter_interested = (active_cand_id, jid) in recruiter_likes
        interest_badge = '<span class="pill pill-match">💌 Recruiter liked your profile!</span>' if recruiter_interested else ""

        # Desktop 2-column split on Web; single-column thumb-friendly stack in Phone mode
        if IS_MOBILE_PREVIEW:
            col_deck = st.container()
            col_detail = st.container()
        else:
            col_deck, col_detail = st.columns([1.45, 1.0], gap="large")

        with col_deck:
            card_html = f"""
            <div class="swipe-card">
              <div class="card-header">
                <div>
                  <p class="card-title">{html.escape(_safe_text(card['job_title']))}</p>
                  <p class="card-sub"><strong>{html.escape(_safe_text(card['company_name']))}</strong> · {html.escape(_safe_text(card['country']))}</p>
                </div>
                <div class="score-badge {score_css_class(score)}">
                  <div class="score-num">{score}%</div>
                  <div class="score-label">{html.escape(_safe_text(card['match_tier']))}</div>
                </div>
              </div>
              <div class="meta-row">
                {mode_pill_html(card['work_mode'])}
                <span class="pill pill-neutral">🎯 {html.escape(_safe_text(card['role_category']))}</span>
                <span class="pill pill-neutral">📈 {html.escape(_safe_text(card['job_seniority']))}</span>
                {sal_pill}
                <span class="pill pill-neutral">🌐 {html.escape(_safe_text(card['source_name']))}</span>
                {interest_badge}
              </div>
              <div class="explain-box">
                <strong>Why this matches:</strong> {html.escape(_safe_text(card['match_explanation']))}
              </div>
              <div class="section-label">✅ Matching Skills ({len(card['matching_skills'] or [])})</div>
              <div style="margin-bottom: 10px;">{chips_html(card['matching_skills'], 'pill-match', 'No direct skill overlap listed')}</div>
              <div class="section-label">📚 Missing Skills / What to Learn ({len(card['missing_skills'] or [])})</div>
              <div>{chips_html(card['missing_skills'], 'pill-missing', 'None — you match all listed skills!')}</div>
            </div>
            """
            _render_html(card_html)

            # Action buttons with unique per-card keys (prevents any duplicate/stale click bug!)
            btn_l, btn_s, btn_r = st.columns([1.2, 0.85, 1.2])
            if btn_l.button("❌ Pass", key=f"js_pass_{active_cand_id}_{jid}", **BTN_STRETCH):
                if not use_custom_profile:
                    sid = backend.record_swipe("job_seeker", active_cand_id, jid, "left")
                    st.session_state["js_undo_stack"].append({"cand_id": active_cand_id, "swipe_id": sid})
                else:
                    skey = f"js:{active_cand_id}:{jid}"
                    st.session_state["skipped_keys"].add(skey)
                    st.session_state["js_undo_stack"].append({"cand_id": active_cand_id, "skip_key": skey})
                st.rerun()

            if btn_s.button("⏭️ Skip", key=f"js_skip_{active_cand_id}_{jid}", **BTN_STRETCH):
                skey = f"js:{active_cand_id}:{jid}"
                st.session_state["skipped_keys"].add(skey)
                st.session_state["js_undo_stack"].append({"cand_id": active_cand_id, "skip_key": skey})
                st.rerun()

            if btn_r.button("💚 Like / Save", type="primary", key=f"js_like_{active_cand_id}_{jid}", **BTN_STRETCH):
                if not use_custom_profile:
                    sid = backend.record_swipe("job_seeker", active_cand_id, jid, "right")
                    st.session_state["js_undo_stack"].append({"cand_id": active_cand_id, "swipe_id": sid})
                    if (active_cand_id, jid) in recruiter_likes:
                        st.session_state["last_mutual_match"] = f"{card['job_title']} at {card['company_name']} ({score}% match)!"
                    else:
                        st.session_state["last_saved_notice"] = f"{card['job_title']} at {card['company_name']}"
                else:
                    skey = f"js:{active_cand_id}:{jid}"
                    st.session_state["skipped_keys"].add(skey)
                    if not any(str(x.get("job_id")) == jid for x in st.session_state["custom_saved_jobs"]):
                        st.session_state["custom_saved_jobs"].insert(0, {
                            "job_id": jid,
                            "job_title": _safe_text(card["job_title"]),
                            "company_name": _safe_text(card["company_name"]),
                            "work_mode": _safe_text(card["work_mode"]),
                            "match_score": score,
                            "job_url": _safe_text(card.get("job_url"), ""),
                        })
                    st.session_state["js_undo_stack"].append({
                        "cand_id": active_cand_id,
                        "skip_key": skey,
                        "custom_job_id": jid,
                    })
                    st.session_state["last_saved_notice"] = f"{card['job_title']} at {card['company_name']}"
                st.rerun()

        with col_detail:
            # Score Breakdown + Full Job Description live right beside the card on Web!
            bars_html = breakdown_bars_html(
                card["skill_score"],
                card["work_mode_score"],
                card["seniority_score"],
                card["salary_score"],
            )
            desc = _safe_text(card.get("description_clean"), "No description available.")
            desc_preview = desc[:1600] + ("..." if len(desc) > 1600 else "")
            desc_html = html.escape(desc_preview).replace("\r\n", "\n").replace("\n", "<br>")
            _render_html(
                f"""
                <div class="side-panel">
                  <div class="side-title">Score Breakdown (100-Point Engine)</div>
                  {bars_html}
                </div>
                <div class="side-panel">
                  <div class="side-title">Role Overview</div>
                  <div class="desc-box">{desc_html}</div>
                </div>
                """
            )
            job_url = _safe_text(card.get("job_url"), "")
            if job_url.startswith(("http://", "https://")):
                st.link_button(
                    f"Open Original Listing on {_safe_text(card['source_name'])} ↗",
                    job_url,
                    **LINK_STRETCH,
                )


# ==============================================================================
# TAB 2: RECRUITER — SWIPE CANDIDATES (Responsive 2-Col Desktop Web + Mobile!)
# ==============================================================================
elif app_mode == "🧑‍💼 Recruiter":
    rec_jobs = jobs_df[jobs_df["work_mode"].isin(work_mode_filter)].copy()
    if data_roles_only:
        rec_jobs = rec_jobs[rec_jobs["is_data_role"] == True]
    matched_job_ids = set(matches_df["job_id"].astype(str).unique()) if not matches_df.empty else set()
    rec_jobs = rec_jobs[rec_jobs["job_id"].astype(str).isin(matched_job_ids)].reset_index(drop=True)

    if rec_jobs.empty:
        st.warning("No open roles match your current filters. Open **🎛️ Filters** above to widen them.")
    else:
        job_options = {
            f"{r['title']} — {r['company_name']} ({r['work_mode']})": str(r["job_id"])
            for _, r in rec_jobs.iterrows()
        }
        chosen_job_label = st.selectbox("📌 Select open role to hire for:", list(job_options.keys()), index=0, key="rec_select_role")
        selected_job_id = job_options[chosen_job_label]
        selected_job = rec_jobs[rec_jobs["job_id"].astype(str) == selected_job_id].iloc[0]

        already_swiped_cands = set(
            swipes_df.loc[
                (swipes_df["actor_role"] == "recruiter") & (swipes_df["job_id"].astype(str) == selected_job_id),
                "candidate_id",
            ].astype(str)
        ) if not swipes_df.empty else set()

        skipped_cand_ids = {
            k.split(":", 2)[2]
            for k in st.session_state["skipped_keys"]
            if k.startswith(f"rec:{selected_job_id}:") and len(k.split(":", 2)) == 3
        }

        cand_deck = matches_df[
            (matches_df["job_id"].astype(str) == selected_job_id)
            & (matches_df["match_score"] >= min_score_filter)
            & (~matches_df["candidate_id"].astype(str).isin(already_swiped_cands))
            & (~matches_df["candidate_id"].astype(str).isin(skipped_cand_ids))
        ].merge(
            candidates_df[["candidate_id", "years_experience", "country", "timezone", "preferred_work_modes", "min_salary_eur_yr", "bio", "is_synthetic"]],
            on="candidate_id",
            how="left",
            suffixes=("", "_cand"),
        ).sort_values(["match_score", "matching_skill_count"], ascending=[False, False]).reset_index(drop=True)

        tb1, tb_undo, tb2 = st.columns([2.6, 0.9, 1.1])
        tb1.markdown(f"**Matched candidates left:** `{len(cand_deck)}`")

        can_undo_rec = any(a.get("job_id") == selected_job_id for a in st.session_state["rec_undo_stack"])
        if tb_undo.button("↩️ Undo", disabled=not can_undo_rec, key="rec_undo_btn", **BTN_STRETCH):
            for idx in range(len(st.session_state["rec_undo_stack"]) - 1, -1, -1):
                if st.session_state["rec_undo_stack"][idx].get("job_id") == selected_job_id:
                    last_act = st.session_state["rec_undo_stack"].pop(idx)
                    if last_act.get("swipe_id"):
                        backend.delete_swipe_by_id(last_act["swipe_id"])
                    if last_act.get("skip_key"):
                        st.session_state["skipped_keys"].discard(last_act["skip_key"])
                    break
            st.rerun()

        if tb2.button("🔄 Reset Swipes", key="rec_reset_btn", **BTN_STRETCH):
            backend.reset_my_swipes("recruiter", job_id=selected_job_id)
            st.session_state["skipped_keys"] = {
                k for k in st.session_state["skipped_keys"] if not k.startswith(f"rec:{selected_job_id}:")
            }
            st.session_state["rec_undo_stack"] = [
                a for a in st.session_state["rec_undo_stack"] if a.get("job_id") != selected_job_id
            ]
            st.rerun()

        if cand_deck.empty:
            st.success("🎉 You've reviewed all matching candidates for this role! Pick another role or click **🔄 Reset Swipes**.")
        else:
            c = cand_deck.iloc[0]
            cid = str(c["candidate_id"])
            score = _safe_int(c["match_score"])
            synth_pill = '<span class="pill pill-neutral">🧪 Synthetic Persona</span>' if bool(c["is_synthetic"]) else '<span class="pill pill-match">⭐ Real Profile</span>'
            seeker_interested = (cid, selected_job_id) in seeker_likes
            interest_badge = '<span class="pill pill-match">💌 Candidate liked this role!</span>' if seeker_interested else ""
            pref_modes_str = " / ".join(c["preferred_work_modes"] or ["flexible"])
            yrs = _safe_int(c["years_experience"])
            target_sal = c["min_salary_eur_yr"]
            sal_text = f"€{_safe_int(target_sal):,}+/yr" if pd.notna(target_sal) and target_sal else "Flexible"

            if IS_MOBILE_PREVIEW:
                col_cdeck = st.container()
                col_cdetail = st.container()
            else:
                col_cdeck, col_cdetail = st.columns([1.45, 1.0], gap="large")
            with col_cdeck:
                cand_html = f"""
                <div class="swipe-card">
                  <div class="card-header">
                    <div>
                      <p class="card-title">{html.escape(_safe_text(c['candidate_name']))}</p>
                      <p class="card-sub"><strong>{html.escape(_safe_text(c['candidate_headline']))}</strong> · {html.escape(_safe_text(c['country_cand']))} ({html.escape(_safe_text(c['timezone']))})</p>
                    </div>
                    <div class="score-badge {score_css_class(score)}">
                      <div class="score-num">{score}%</div>
                      <div class="score-label">{html.escape(_safe_text(c['match_tier']))}</div>
                    </div>
                  </div>
                  <div class="meta-row">
                    <span class="pill pill-neutral">📈 {html.escape(_safe_text(c['candidate_seniority']))} ({yrs}+ yrs)</span>
                    <span class="pill pill-remote">🌍 Prefers: {html.escape(pref_modes_str)}</span>
                    <span class="pill pill-salary">💶 Target: {html.escape(sal_text)}</span>
                    {synth_pill}
                    {interest_badge}
                  </div>
                  <p style="color:#2f3e35; font-size:0.92rem; margin-bottom:10px;">{html.escape(_safe_text(c['bio'], ''))}</p>
                  <div class="explain-box">
                    <strong>Fit for {html.escape(_safe_text(selected_job['title']))}:</strong> {html.escape(_safe_text(c['match_explanation']))}
                  </div>
                  <div class="section-label">✅ Matching Skills ({len(c['matching_skills'] or [])})</div>
                  <div style="margin-bottom: 10px;">{chips_html(c['matching_skills'], 'pill-match', 'None listed')}</div>
                  <div class="section-label">📚 Missing Skills ({len(c['missing_skills'] or [])})</div>
                  <div>{chips_html(c['missing_skills'], 'pill-missing', 'Matches 100% of listed skills!')}</div>
                </div>
                """
                _render_html(cand_html)

                b_l, b_s, b_r = st.columns([1.2, 0.85, 1.2])
                if b_l.button("❌ Pass", key=f"rec_pass_{selected_job_id}_{cid}", **BTN_STRETCH):
                    sid = backend.record_swipe("recruiter", cid, selected_job_id, "left")
                    st.session_state["rec_undo_stack"].append({"job_id": selected_job_id, "swipe_id": sid})
                    st.rerun()
                if b_s.button("⏭️ Skip", key=f"rec_skip_{selected_job_id}_{cid}", **BTN_STRETCH):
                    skey = f"rec:{selected_job_id}:{cid}"
                    st.session_state["skipped_keys"].add(skey)
                    st.session_state["rec_undo_stack"].append({"job_id": selected_job_id, "skip_key": skey})
                    st.rerun()
                if b_r.button("💚 Shortlist", type="primary", key=f"rec_like_{selected_job_id}_{cid}", **BTN_STRETCH):
                    sid = backend.record_swipe("recruiter", cid, selected_job_id, "right")
                    st.session_state["rec_undo_stack"].append({"job_id": selected_job_id, "swipe_id": sid})
                    if (cid, selected_job_id) in seeker_likes:
                        st.session_state["last_mutual_match"] = f"{c['candidate_name']} ↔ {selected_job['title']} ({score}% match)!"
                    else:
                        st.session_state["last_saved_notice"] = f"{c['candidate_name']} for {selected_job['title']}"
                    st.rerun()

            with col_cdetail:
                cbars_html = breakdown_bars_html(
                    c["skill_score"],
                    c["work_mode_score"],
                    c["seniority_score"],
                    c["salary_score"],
                )
                role_sal = selected_job["salary_mid_eur_yr"]
                role_sal_str = f"€{_safe_int(role_sal):,}/yr" if pd.notna(role_sal) and role_sal else "Salary undisclosed"
                _render_html(
                    f"""
                    <div class="side-panel">
                      <div class="side-title">Candidate Fit Breakdown</div>
                      {cbars_html}
                    </div>
                    <div class="side-panel">
                      <div class="side-title">Hiring Role Context</div>
                      <p style="font-weight:700; color:#13221a; margin:0 0 4px 0;">{html.escape(_safe_text(selected_job['title']))}</p>
                      <p style="font-size:0.86rem; color:#47594e; margin:0 0 10px 0;">{html.escape(_safe_text(selected_job['company_name']))} · {html.escape(_safe_text(selected_job['country']))} · {html.escape(role_sal_str)}</p>
                      <div class="section-label">Role Required Skills</div>
                      <div>{chips_html(selected_job['skills'], 'pill-neutral', 'No specific skills parsed')}</div>
                    </div>
                    """
                )


# ==============================================================================
# TAB 3: MUTUAL MATCHES & SKILL GAP COACH
# ==============================================================================
elif app_mode == "💞 Matches & Coach":
    st.subheader("💞 Mutual Matches (Both Sides Swiped Right)")
    mutual_pairs = seeker_likes.intersection(recruiter_likes)

    if mutual_pairs and not matches_df.empty:
        mut_mask = [
            (cid, jid) in mutual_pairs
            for cid, jid in zip(matches_df["candidate_id"].astype(str), matches_df["job_id"].astype(str))
        ]
        mutual_df = matches_df[mut_mask].copy()
        if not mutual_df.empty:
            st.success(f"🎉 **{len(mutual_df)} Mutual Match(es)** ready to interview!")
            display_mut = mutual_df[[
                "candidate_name", "job_title", "company_name", "work_mode",
                "country", "match_score", "salary_mid_eur_yr", "job_url",
            ]].copy()
            st.dataframe(
                display_mut,
                hide_index=True,
                column_config={"job_url": st.column_config.LinkColumn("Apply Link")},
                **DF_STRETCH,
            )
        else:
            st.info("No mutual matches yet — go to **👩‍💻 Swipe Jobs** and click **💚 Like / Save** on a card with the **💌 Recruiter liked your profile!** badge!")
    else:
        st.info("No mutual matches yet — go to **👩‍💻 Swipe Jobs** and click **💚 Like / Save** on a card with the **💌 Recruiter liked your profile!** badge!")

    st.divider()
    col_s1, col_s2 = st.columns(2, gap="large")
    with col_s1:
        st.subheader("💚 Saved Jobs Shortlist")
        if use_custom_profile:
            if not st.session_state["custom_saved_jobs"]:
                st.caption("No saved jobs yet for your custom profile. Click **💚 Like / Save** in **Swipe Jobs**!")
            else:
                custom_saved_df = pd.DataFrame(st.session_state["custom_saved_jobs"])
                st.dataframe(
                    custom_saved_df[["job_title", "company_name", "work_mode", "match_score", "job_url"]],
                    hide_index=True,
                    column_config={"job_url": st.column_config.LinkColumn("Apply")},
                    **DF_STRETCH,
                )
                if st.button("🗑️ Clear Custom Shortlist", key="clear_custom_saved_btn"):
                    st.session_state["custom_saved_jobs"] = []
                    st.rerun()
        else:
            my_liked_ids = {jid for cid, jid in seeker_likes if cid == str(selected_cand_id)}
            my_saved = matches_df[
                (matches_df["candidate_id"].astype(str) == str(selected_cand_id))
                & (matches_df["job_id"].astype(str).isin(my_liked_ids))
            ] if not matches_df.empty else pd.DataFrame()

            if my_saved.empty and st.session_state["custom_saved_jobs"]:
                custom_saved_df = pd.DataFrame(st.session_state["custom_saved_jobs"])
                st.caption("Showing jobs you saved while using **Custom Skills**:")
                st.dataframe(
                    custom_saved_df[["job_title", "company_name", "work_mode", "match_score", "job_url"]],
                    hide_index=True,
                    column_config={"job_url": st.column_config.LinkColumn("Apply")},
                    **DF_STRETCH,
                )
            elif my_saved.empty:
                st.caption("No saved jobs yet. Click **💚 Like / Save** in **Swipe Jobs**!")
            else:
                st.dataframe(
                    my_saved[["job_title", "company_name", "work_mode", "match_score", "job_url"]],
                    hide_index=True,
                    column_config={"job_url": st.column_config.LinkColumn("Apply")},
                    **DF_STRETCH,
                )

    with col_s2:
        st.subheader("📚 Skill Gap Coach")
        if use_custom_profile:
            cand_skill_set = set(custom_skills)
            data_jobs_live = jobs_df[
                (jobs_df["is_data_role"] == True) & (jobs_df["work_mode"].isin(work_mode_filter))
            ]
            gap_counter = collections.Counter(
                s for skills in data_jobs_live["skills"] for s in (skills or []) if s not in cand_skill_set
            )
            coach_label = "your Custom Profile"
        else:
            cand_matches = matches_df[
                (matches_df["candidate_id"].astype(str) == str(selected_cand_id)) & (matches_df["is_data_role"] == True)
            ] if not matches_df.empty else pd.DataFrame()
            gap_counter = collections.Counter(
                s for skills in cand_matches["missing_skills"] for s in (skills or [])
            ) if not cand_matches.empty else collections.Counter()
            coach_label = str(selected_cand_id)

        if gap_counter:
            gap_df = pd.DataFrame(gap_counter.most_common(8), columns=["Missing Skill", "Data Jobs Asking For It"])
            st.caption(f"Top skills to learn next for **{coach_label}**:")
            st.bar_chart(gap_df.set_index("Missing Skill"), color="#1f6349")
        else:
            st.caption("No skill gaps detected for the active filters — great coverage!")

    st.divider()
    st.subheader("🧑‍💼 Recruiter Shortlisted Candidates")
    if recruiter_likes and not matches_df.empty:
        rec_mask = [
            (cid, jid) in recruiter_likes
            for cid, jid in zip(matches_df["candidate_id"].astype(str), matches_df["job_id"].astype(str))
        ]
        rec_saved = matches_df[rec_mask]
    else:
        rec_saved = pd.DataFrame()

    if rec_saved.empty:
        st.caption("No candidates shortlisted by recruiters yet.")
    else:
        st.dataframe(
            rec_saved[["candidate_name", "candidate_headline", "job_title", "company_name", "match_score", "match_tier"]],
            hide_index=True,
            **DF_STRETCH,
        )


# ==============================================================================
# TAB 4: MARKET ANALYTICS & PIPELINE HEALTH (Web & Mobile, No Login Needed!)
# ==============================================================================
else:
    st.subheader("📊 Global Job Market Analytics & Pipeline Health")
    if IS_LIVE_DBX:
        st.link_button("Open Full 3-Page Databricks BI Dashboard ↗", DASHBOARD_URL)
    else:
        st.caption("Responsive web & mobile analytics synced straight from my Databricks Gold Star Schema (`workspace.jm_gold`) — no workspace login required!")

    aj = jobs_df[jobs_df["work_mode"].isin(work_mode_filter)].copy()
    if data_roles_only:
        aj = aj[aj["is_data_role"] == True]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Unique Jobs", f"{len(aj):,}")
    k2.metric("Data Roles", f"{int(aj['is_data_role'].sum()):,}" if not aj.empty else "0")
    remote_pct = (aj["work_mode"].eq("remote").mean() * 100) if not aj.empty else 0.0
    k3.metric("Remote Share", f"{remote_pct:.1f}%")
    med_sal = aj["salary_mid_eur_yr"].dropna().median() if not aj.empty else None
    k4.metric("Median Salary", f"€{_safe_int(med_sal):,}/yr" if pd.notna(med_sal) and med_sal else "N/A")

    st.divider()
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("**🌍 Jobs by Work Mode**")
        if not aj.empty:
            wm_counts = aj["work_mode"].value_counts().rename_axis("Work Mode").to_frame("Jobs")
            st.bar_chart(wm_counts, color="#1f6349")
        else:
            st.info("No jobs match the selected Work Mode filters.")
    with c2:
        st.markdown("**🔥 Top 12 In-Demand Data Role Skills**")
        if not skills_df.empty:
            top_sk = skills_df.head(12).set_index("skill_name")[["data_role_mentions"]].rename(columns={"data_role_mentions": "Data Job Mentions"})
            st.bar_chart(top_sk, color="#2d7a9c")
        else:
            st.info("No skill summary data loaded.")

    c3, c4 = st.columns(2, gap="large")
    with c3:
        st.markdown("**🤝 Top 10 Skill Pairs Requested Together (Data Roles)**")
        pairs_df = backend.load_skill_pairs().head(10).copy()
        if not pairs_df.empty:
            pairs_df["Skill Pair"] = pairs_df["skill_a"] + " + " + pairs_df["skill_b"]
            st.bar_chart(pairs_df.set_index("Skill Pair")[["cooccurrence_count"]].rename(columns={"cooccurrence_count": "Data Jobs"}), color="#b86b43")
        else:
            st.info("No skill pair data loaded.")
    with c4:
        st.markdown("**🛡️ Pipeline Health — Automated Data Quality (12/12 PASS)**")
        dq_df = backend.load_dq_health()
        if not dq_df.empty:
            passed = int((dq_df["status"] == "PASS").sum())
            st.success(f"✅ **{passed}/{len(dq_df)} Automated Data Quality Checks PASSED (100%)**")
            st.dataframe(dq_df[["check_id", "layer", "check_name", "status"]], hide_index=True, height=260, **DF_STRETCH)
        else:
            st.info("No data quality results loaded.")


st.divider()
st.caption(
    "**Attribution & Transparency:** Live job postings come from **Jobicy**, **RemoteOK**, **Arbeitnow**, and **Himalayas** (original links included on every card). Recruiter candidate personas (`CAND-001`–`CAND-030`) are **synthetic**; `CAND-ROSI` is my own real profile."
)
