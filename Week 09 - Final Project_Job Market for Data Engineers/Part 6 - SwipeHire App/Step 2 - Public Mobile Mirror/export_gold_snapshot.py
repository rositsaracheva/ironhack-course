#!/usr/bin/env python3
"""
==============================================================================
Part 6 - Step 2: Export Gold Tables Snapshot for Public Mobile Mirror
==============================================================================
Why I run this script:
  My live SwipeHire app runs on Databricks Apps (protected by workspace SSO).
  To also share a ZERO-LOGIN, phone-friendly public portfolio link via WhatsApp,
  LinkedIn, and my CV (hosted free on Streamlit Community Cloud), I export a
  clean snapshot of my Gold Delta tables (`workspace.jm_gold.*`) into
  `gold_snapshot/*.json`.

  When SwipeHire runs in Databricks Apps, it reads/writes LIVE to my SQL
  Warehouse. When it runs on Streamlit Community Cloud, it reads this Gold
  snapshot automatically so anyone on a phone can swipe jobs & explore my
  analytics with zero login!
"""

import json
import os
import subprocess

DATABRICKS_BIN = os.path.expanduser("~/.local/bin/databricks")
PROFILE = "job-market"
WAREHOUSE_ID = "f385f8c8f120d20d"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_DIR = os.path.normpath(
    os.path.join(SCRIPT_DIR, "..", "Step 1 - SwipeHire Streamlit App", "gold_snapshot")
)
os.makedirs(SNAPSHOT_DIR, exist_ok=True)


def query_table(sql_stmt: str) -> list:
    """I run a SQL query via the Databricks Statement Execution API and return list of dicts."""
    payload = json.dumps({
        "warehouse_id": WAREHOUSE_ID,
        "catalog": "workspace",
        "schema": "jm_gold",
        "statement": sql_stmt,
        "wait_timeout": "50s",
        "on_wait_timeout": "CONTINUE",
    })
    out = subprocess.check_output(
        [DATABRICKS_BIN, "api", "post", "/api/2.0/sql/statements", "--profile", PROFILE, "--json", payload],
        text=True,
    )
    res = json.loads(out)
    state = res.get("status", {}).get("state")
    if state != "SUCCEEDED":
        raise RuntimeError(f"Query failed ({state}): {res.get('status')}")
    cols = [c["name"] for c in res["manifest"]["schema"]["columns"]]
    rows = res.get("result", {}).get("data_array", [])
    return [dict(zip(cols, row)) for row in rows]


EXPORTS = {
    "dim_candidate.json": """
        SELECT
            candidate_id, full_name, headline, target_role_category,
            seniority, years_experience, country, timezone,
            to_json(preferred_work_modes) AS preferred_work_modes,
            min_salary_eur_yr, to_json(skills) AS skills, bio, is_synthetic
        FROM workspace.jm_gold.dim_candidate
        ORDER BY is_synthetic ASC, candidate_id ASC
    """,
    "fact_job_posting.json": """
        SELECT
            job_id, source_name, title, company_name, country, location_raw,
            work_mode, employment_type, seniority, is_data_role, role_category,
            salary_min_eur_yr, salary_max_eur_yr, salary_mid_eur_yr,
            to_json(skills) AS skills, skill_count,
            LEFT(description_clean, 1600) AS description_clean,
            job_url, CAST(published_date AS STRING) AS published_date
        FROM workspace.jm_gold.fact_job_posting
        ORDER BY is_data_role DESC, salary_mid_eur_yr DESC NULLS LAST
    """,
    "fact_job_candidate_match.json": """
        SELECT
            m.candidate_id, m.candidate_name, m.candidate_headline, m.candidate_seniority,
            m.job_id, m.job_title, m.company_name, m.role_category, m.is_data_role,
            m.work_mode, m.job_seniority, m.country, m.salary_mid_eur_yr,
            m.source_name, m.job_url, m.match_score, m.skill_score,
            m.work_mode_score, m.seniority_score, m.salary_score,
            m.match_tier,
            to_json(m.matching_skills) AS matching_skills,
            to_json(m.missing_skills) AS missing_skills,
            m.matching_skill_count, m.missing_skill_count, m.match_explanation
        FROM workspace.jm_gold.fact_job_candidate_match m
        ORDER BY m.match_score DESC, m.matching_skill_count DESC
    """,
    "dim_skill.json": """
        SELECT skill_name, skill_category, total_mentions, data_role_mentions
        FROM workspace.jm_gold.dim_skill
        ORDER BY data_role_mentions DESC, total_mentions DESC
    """,
    "agg_skill_cooccurrence.json": """
        SELECT skill_a, skill_b, cooccurrence_count
        FROM workspace.jm_gold.agg_skill_cooccurrence
        ORDER BY cooccurrence_count DESC
        LIMIT 15
    """,
    "dq_pipeline_health.json": """
        SELECT run_timestamp, check_id, layer, table_name, check_name, status, actual_value, expected_rule, details
        FROM workspace.jm_gold.dq_pipeline_health
        ORDER BY check_id
    """,
    "dq_layer_summary.json": """
        SELECT layer_order, layer, table_name, row_count
        FROM workspace.jm_gold.dq_layer_summary
        ORDER BY layer_order, row_count DESC
    """,
    "app_swipes_seed.json": """
        SELECT swipe_id, actor_role, candidate_id, job_id, direction, swiped_at
        FROM workspace.jm_gold.app_swipes
        WHERE actor_role = 'recruiter'
        ORDER BY swiped_at DESC
    """,
}

print(f"Exporting {len(EXPORTS)} Gold snapshots to: {SNAPSHOT_DIR}\n")
for fname, query in EXPORTS.items():
    records = query_table(query)
    out_path = os.path.join(SNAPSHOT_DIR, fname)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)
    size_kb = os.path.getsize(out_path) / 1024
    print(f"  ✅ {fname:32s} | {len(records):4d} rows | {size_kb:6.1f} KB")

print("\n🎉 Gold snapshot exported cleanly for mobile/public deployment!")
