"""
==============================================================================
Part 6 - Step 1 & 2: SwipeHire Dual-Mode Backend (Databricks + Public Web/Mobile)
==============================================================================
I designed this backend to work seamlessly in TWO environments with zero code
changes and zero swipe crashes:
  1. LIVE DATABRICKS MODE (when deployed in Databricks Apps with
     DATABRICKS_WAREHOUSE_ID injected via app.yaml):
       - Authenticates automatically using Databricks SDK Config() (Service Principal)
       - Reads live Gold Delta tables (`workspace.jm_gold.*`)
       - Writes right/left swipes back to `workspace.jm_gold.app_swipes` using
         safe named SQL parameters, with an automatic session-state fallback so
         a sleeping warehouse or transient error can NEVER crash the web app!
  2. PUBLIC WEB & MOBILE MODE (when hosted free on Streamlit Community Cloud for
     live web demos, WhatsApp, LinkedIn, and CV sharing with ZERO login):
       - Reads my exported Gold snapshot (`gold_snapshot/*.json`, synced directly
         from `workspace.jm_gold`)
       - Stores each visitor's swipes privately in `st.session_state` so every
         web and phone user can swipe, undo, reset, and trigger Mutual Matches
         independently!
"""

import ast
import json
import os
import uuid
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_DIR = os.path.join(APP_DIR, "gold_snapshot")

SWIPE_COLS = ["swipe_id", "actor_role", "candidate_id", "job_id", "direction", "swiped_at"]


def is_databricks_live() -> bool:
    """Returns True when running inside Databricks Apps with an attached SQL Warehouse."""
    return bool(os.getenv("DATABRICKS_WAREHOUSE_ID"))


@st.cache_resource
def get_sql_connection():
    """
    I open a cached connection to my Serverless Starter SQL Warehouse using
    Databricks SDK Config() so every Streamlit rerun reuses the same connection.
    """
    from databricks import sql
    from databricks.sdk.core import Config

    cfg = Config()
    warehouse_id = os.getenv("DATABRICKS_WAREHOUSE_ID")
    hostname = cfg.host.replace("https://", "").replace("http://", "").rstrip("/")
    return sql.connect(
        server_hostname=hostname,
        http_path=f"/sql/1.0/warehouses/{warehouse_id}",
        credentials_provider=lambda: cfg.authenticate,
    )


def _execute_query(query: str, params=None, fetch: bool = True) -> pd.DataFrame:
    """
    I run a SQL statement against Databricks SQL Warehouse with automatic
    single retry if the serverless warehouse auto-stopped while idle.
    """
    for attempt in range(2):
        try:
            conn = get_sql_connection()
            with conn.cursor() as cursor:
                if params is not None:
                    cursor.execute(query, parameters=params)
                else:
                    cursor.execute(query)
                if not fetch:
                    return pd.DataFrame()
                rows = cursor.fetchall()
                cols = [desc[0] for desc in cursor.description]
                return pd.DataFrame(rows, columns=cols)
        except Exception:
            if attempt == 0:
                get_sql_connection.clear()
            else:
                raise


def _load_snapshot_df(filename: str) -> pd.DataFrame:
    """I load one exported Gold JSON snapshot file into a Pandas DataFrame."""
    path = os.path.join(SNAPSHOT_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return pd.DataFrame(data)


def parse_list_col(val) -> list:
    """Safely normalises ARRAY<STRING> / JSON array strings into a Python list."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return []
    if isinstance(val, list):
        return [str(x) for x in val if x is not None]
    if hasattr(val, "tolist"):
        return [str(x) for x in val.tolist() if x is not None]
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return []
        if s.startswith("["):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    return [str(x) for x in parsed]
            except Exception:
                try:
                    parsed = ast.literal_eval(s)
                    if isinstance(parsed, list):
                        return [str(x) for x in parsed]
                except Exception:
                    pass
        return [item.strip() for item in s.split(",") if item.strip()]
    return []


def _to_bool(v) -> bool:
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("true", "1", "yes")


def _to_float_or_none(v):
    if v is None or v == "" or (isinstance(v, float) and pd.isna(v)):
        return None
    try:
        return float(v)
    except Exception:
        return None


def _clean_str_cols(df: pd.DataFrame, cols: tuple, default: str = "") -> pd.DataFrame:
    """Replaces NaN/None in text columns with clean strings so UI cards never display 'nan'."""
    for col in cols:
        if col in df.columns:
            df[col] = df[col].fillna(default).astype(str)
    return df


@st.cache_data(ttl=300)
def load_candidates() -> pd.DataFrame:
    """I load all 31 candidate profiles (my real profile + 30 synthetic personas)."""
    if is_databricks_live():
        df = _execute_query("""
            SELECT
                candidate_id, full_name, headline, target_role_category,
                seniority, years_experience, country, timezone,
                preferred_work_modes, min_salary_eur_yr, skills, bio, is_synthetic
            FROM workspace.jm_gold.dim_candidate
            ORDER BY is_synthetic ASC, candidate_id ASC
        """)
    else:
        df = _load_snapshot_df("dim_candidate.json")

    if not df.empty:
        _clean_str_cols(
            df,
            ("candidate_id", "full_name", "headline", "target_role_category", "seniority", "country", "timezone", "bio"),
        )
        df["skills"] = df["skills"].apply(parse_list_col)
        df["preferred_work_modes"] = df["preferred_work_modes"].apply(parse_list_col)
        df["is_synthetic"] = df["is_synthetic"].apply(_to_bool)
        df["years_experience"] = pd.to_numeric(df["years_experience"], errors="coerce").fillna(0).astype(int)
        df["min_salary_eur_yr"] = df["min_salary_eur_yr"].apply(_to_float_or_none)
    return df


@st.cache_data(ttl=300)
def load_jobs() -> pd.DataFrame:
    """I load all clean Gold job postings."""
    if is_databricks_live():
        df = _execute_query("""
            SELECT
                job_id, source_name, title, company_name, country, location_raw,
                work_mode, employment_type, seniority, is_data_role, role_category,
                salary_min_eur_yr, salary_max_eur_yr, salary_mid_eur_yr,
                skills, skill_count, description_clean, job_url, published_date
            FROM workspace.jm_gold.fact_job_posting
            ORDER BY is_data_role DESC, salary_mid_eur_yr DESC NULLS LAST
        """)
    else:
        df = _load_snapshot_df("fact_job_posting.json")

    if not df.empty:
        _clean_str_cols(
            df,
            ("job_id", "source_name", "title", "company_name", "country", "location_raw",
             "work_mode", "employment_type", "seniority", "role_category", "description_clean", "job_url"),
        )
        df["skills"] = df["skills"].apply(parse_list_col)
        df["is_data_role"] = df["is_data_role"].apply(_to_bool)
        df["skill_count"] = pd.to_numeric(df["skill_count"], errors="coerce").fillna(0).astype(int)
        for col in ("salary_min_eur_yr", "salary_max_eur_yr", "salary_mid_eur_yr"):
            df[col] = df[col].apply(_to_float_or_none)
    return df


@st.cache_data(ttl=300)
def load_matches() -> pd.DataFrame:
    """I load the pre-computed 100-point Match Engine scores from Gold."""
    if is_databricks_live():
        df = _execute_query("""
            SELECT
                m.candidate_id, m.candidate_name, m.candidate_headline, m.candidate_seniority,
                m.job_id, m.job_title, m.company_name, m.role_category, m.is_data_role,
                m.work_mode, m.job_seniority, m.country, m.salary_mid_eur_yr,
                m.source_name, m.job_url, m.match_score, m.skill_score,
                m.work_mode_score, m.seniority_score, m.salary_score,
                m.match_tier, m.matching_skills, m.missing_skills,
                m.matching_skill_count, m.missing_skill_count, m.match_explanation,
                j.description_clean
            FROM workspace.jm_gold.fact_job_candidate_match m
            LEFT JOIN workspace.jm_gold.fact_job_posting j ON m.job_id = j.job_id
            ORDER BY m.match_score DESC, m.matching_skill_count DESC
        """)
    else:
        df = _load_snapshot_df("fact_job_candidate_match.json")
        # Join description_clean from fact_job_posting in memory so the JSON snapshot stays tiny & fast
        jobs_desc = load_jobs()[["job_id", "description_clean"]]
        df = df.merge(jobs_desc, on="job_id", how="left")

    if not df.empty:
        _clean_str_cols(
            df,
            ("candidate_id", "candidate_name", "candidate_headline", "candidate_seniority",
             "job_id", "job_title", "company_name", "role_category", "work_mode",
             "job_seniority", "country", "source_name", "job_url", "match_tier",
             "match_explanation", "description_clean"),
        )
        df["matching_skills"] = df["matching_skills"].apply(parse_list_col)
        df["missing_skills"] = df["missing_skills"].apply(parse_list_col)
        df["is_data_role"] = df["is_data_role"].apply(_to_bool)
        for col in ("match_score", "matching_skill_count", "missing_skill_count"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        for col in ("skill_score", "work_mode_score", "seniority_score", "salary_score"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).astype(float)
        df["salary_mid_eur_yr"] = df["salary_mid_eur_yr"].apply(_to_float_or_none)
    return df


@st.cache_data(ttl=300)
def load_skills_summary() -> pd.DataFrame:
    """I load top skills counts for the custom profile picker and analytics charts."""
    if is_databricks_live():
        df = _execute_query("""
            SELECT skill_name, skill_category, total_mentions, data_role_mentions
            FROM workspace.jm_gold.dim_skill
            ORDER BY data_role_mentions DESC, total_mentions DESC
        """)
    else:
        df = _load_snapshot_df("dim_skill.json")
    if not df.empty:
        _clean_str_cols(df, ("skill_name", "skill_category"))
        for col in ("total_mentions", "data_role_mentions"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    return df


def load_all_skill_names() -> list:
    df = load_skills_summary()
    return df["skill_name"].tolist() if not df.empty else []


@st.cache_data(ttl=300)
def load_skill_pairs() -> pd.DataFrame:
    """I load Top 15 co-occurring skill pairs in Data Roles."""
    if is_databricks_live():
        df = _execute_query("""
            SELECT skill_a, skill_b, cooccurrence_count
            FROM workspace.jm_gold.agg_skill_cooccurrence
            ORDER BY cooccurrence_count DESC
            LIMIT 15
        """)
    else:
        df = _load_snapshot_df("agg_skill_cooccurrence.json")
    if not df.empty:
        _clean_str_cols(df, ("skill_a", "skill_b"))
        df["cooccurrence_count"] = pd.to_numeric(df["cooccurrence_count"], errors="coerce").fillna(0).astype(int)
    return df


@st.cache_data(ttl=300)
def load_dq_health() -> pd.DataFrame:
    """I load my 12 automated Data Quality check results."""
    if is_databricks_live():
        return _execute_query("""
            SELECT run_timestamp, check_id, layer, table_name, check_name, status, actual_value, expected_rule, details
            FROM workspace.jm_gold.dq_pipeline_health
            ORDER BY check_id
        """)
    return _load_snapshot_df("dq_pipeline_health.json")


@st.cache_data(ttl=300)
def load_dq_layers() -> pd.DataFrame:
    """I load Bronze -> Silver -> Gold table row counts."""
    if is_databricks_live():
        df = _execute_query("""
            SELECT layer_order, layer, table_name, row_count
            FROM workspace.jm_gold.dq_layer_summary
            ORDER BY layer_order, row_count DESC
        """)
    else:
        df = _load_snapshot_df("dq_layer_summary.json")
    if not df.empty:
        df["row_count"] = pd.to_numeric(df["row_count"], errors="coerce").fillna(0).astype(int)
    return df


@st.cache_data(ttl=30)
def _load_live_swipes() -> pd.DataFrame:
    return _execute_query("""
        SELECT swipe_id, actor_role, candidate_id, job_id, direction, swiped_at
        FROM workspace.jm_gold.app_swipes
        ORDER BY swiped_at DESC
    """)


def _ensure_demo_swipes() -> list:
    """Initialises per-visitor swipe session state cleanly."""
    if "demo_swipes" not in st.session_state:
        try:
            seed_df = _load_snapshot_df("app_swipes_seed.json")
            records = seed_df.to_dict("records") if not seed_df.empty else []
        except Exception:
            records = []
        st.session_state["demo_swipes"] = records
    return st.session_state["demo_swipes"]


def load_swipes() -> pd.DataFrame:
    """
    In Live Databricks mode, reads from workspace.jm_gold.app_swipes (merged with
    any session fallback swipes if a transient SQL issue occurred).
    In Public Web/Mobile mode, uses per-visitor session state seeded with the
    4 demo recruiter likes so every user gets a clean private session!
    """
    if is_databricks_live():
        try:
            base_df = _load_live_swipes()
        except Exception:
            base_df = pd.DataFrame(columns=SWIPE_COLS)
        overlay = st.session_state.get("live_swipes_fallback", [])
        if overlay:
            base_df = pd.concat([pd.DataFrame(overlay, columns=SWIPE_COLS), base_df], ignore_index=True)
        removed_ids = st.session_state.get("live_removed_swipe_ids", set())
        if removed_ids and not base_df.empty:
            base_df = base_df[~base_df["swipe_id"].astype(str).isin(removed_ids)]
        return _clean_str_cols(base_df.copy(), tuple(SWIPE_COLS))

    records = _ensure_demo_swipes()
    df = pd.DataFrame(records, columns=SWIPE_COLS) if records else pd.DataFrame(columns=SWIPE_COLS)
    return _clean_str_cols(df, tuple(SWIPE_COLS))


def record_swipe(actor_role: str, candidate_id: str, job_id: str, direction: str) -> str:
    """
    Persists a right/left swipe to Delta Lake (Databricks) or session state
    (Public Web/Mobile), returning the new swipe_id so Undo works cleanly!
    Never raises an unhandled crash to the UI.
    """
    swipe_id = str(uuid.uuid4())[:12]
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rec = {
        "swipe_id": swipe_id,
        "actor_role": str(actor_role),
        "candidate_id": str(candidate_id),
        "job_id": str(job_id),
        "direction": str(direction),
        "swiped_at": now_iso,
    }

    if is_databricks_live():
        try:
            _execute_query(
                """
                INSERT INTO workspace.jm_gold.app_swipes
                    (swipe_id, actor_role, candidate_id, job_id, direction, swiped_at)
                VALUES (:swipe_id, :actor_role, :candidate_id, :job_id, :direction, :swiped_at)
                """,
                params=rec,
                fetch=False,
            )
            _load_live_swipes.clear()
        except Exception:
            # Seamless fallback to session state so the live web demo NEVER breaks!
            st.session_state.setdefault("live_swipes_fallback", []).insert(0, rec)
    else:
        _ensure_demo_swipes().insert(0, rec)

    return swipe_id


def delete_swipe_by_id(swipe_id: str) -> None:
    """Removes a single swipe by ID so the Undo button works in both live and public modes."""
    if not swipe_id:
        return
    sid = str(swipe_id)
    if is_databricks_live():
        try:
            _execute_query(
                "DELETE FROM workspace.jm_gold.app_swipes WHERE swipe_id = :swipe_id",
                params={"swipe_id": sid},
                fetch=False,
            )
            _load_live_swipes.clear()
        except Exception:
            st.session_state.setdefault("live_removed_swipe_ids", set()).add(sid)
        if "live_swipes_fallback" in st.session_state:
            st.session_state["live_swipes_fallback"] = [
                r for r in st.session_state["live_swipes_fallback"] if str(r.get("swipe_id")) != sid
            ]
    else:
        records = _ensure_demo_swipes()
        st.session_state["demo_swipes"] = [r for r in records if str(r.get("swipe_id")) != sid]


def reset_my_swipes(actor_role: str, candidate_id: str = None, job_id: str = None) -> None:
    """Resets swipes for the active candidate/job so live demos can be replayed cleanly."""
    if is_databricks_live():
        try:
            if actor_role == "job_seeker" and candidate_id:
                _execute_query(
                    "DELETE FROM workspace.jm_gold.app_swipes WHERE actor_role = 'job_seeker' AND candidate_id = :cid",
                    params={"cid": str(candidate_id)},
                    fetch=False,
                )
            elif actor_role == "recruiter" and job_id:
                _execute_query(
                    "DELETE FROM workspace.jm_gold.app_swipes WHERE actor_role = 'recruiter' AND job_id = :jid",
                    params={"jid": str(job_id)},
                    fetch=False,
                )
            _load_live_swipes.clear()
        except Exception:
            pass
        if "live_swipes_fallback" in st.session_state:
            if actor_role == "job_seeker" and candidate_id:
                st.session_state["live_swipes_fallback"] = [
                    r for r in st.session_state["live_swipes_fallback"]
                    if not (r["actor_role"] == "job_seeker" and str(r["candidate_id"]) == str(candidate_id))
                ]
            elif actor_role == "recruiter" and job_id:
                st.session_state["live_swipes_fallback"] = [
                    r for r in st.session_state["live_swipes_fallback"]
                    if not (r["actor_role"] == "recruiter" and str(r["job_id"]) == str(job_id))
                ]
    else:
        records = _ensure_demo_swipes()
        if actor_role == "job_seeker" and candidate_id:
            st.session_state["demo_swipes"] = [
                r for r in records
                if not (r["actor_role"] == "job_seeker" and str(r["candidate_id"]) == str(candidate_id))
            ]
        elif actor_role == "recruiter" and job_id:
            st.session_state["demo_swipes"] = [
                r for r in records
                if not (r["actor_role"] == "recruiter" and str(r["job_id"]) == str(job_id))
            ]
