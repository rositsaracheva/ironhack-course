# Databricks notebook source
# MAGIC %md
# MAGIC # Part 5 — Step 1: Candidate Profiles & Two-Sided Match Engine (*SwipeHire*)
# MAGIC
# MAGIC **Project:** Job Market Analytics Pipeline for Data Engineers (*SwipeHire*)
# MAGIC
# MAGIC **What I am building in this notebook:**
# MAGIC To power my "Tinder-style" matching app (**SwipeHire**) for both **Job Seekers** and **Recruiters**, I create:
# MAGIC 1. **`workspace.jm_gold.dim_candidate`** — **31 candidate profiles**:
# MAGIC    - My own real Data Engineer profile (`CAND-ROSI`, `is_synthetic = false`) for the Job Seeker experience.
# MAGIC    - **30 realistic synthetic candidates** (`CAND-001` to `CAND-030`, `is_synthetic = true`) across Junior, Mid, Senior, and Lead Data/Tech personas for the Recruiter experience (transparently synthetic so no real personal data is ever used).
# MAGIC 2. **`workspace.jm_gold.fact_job_candidate_match`** — my **transparent, explainable 100-point weighted matching engine** scoring candidates against real live job postings from `workspace.jm_gold.fact_job_posting`:
# MAGIC    - **60% Skill Overlap** — what fraction of the job's required skills the candidate already has
# MAGIC    - **20% Work Mode Fit** — whether the job (`remote` / `hybrid` / `on-site`) matches the candidate's preferred work modes
# MAGIC    - **10% Seniority Alignment** — how closely the job's level matches the candidate's experience tier
# MAGIC    - **10% Salary Fit** — whether the job's normalised EUR salary meets the candidate's target
# MAGIC    - Plus **explainability fields**: `matching_skills`, `missing_skills` (tells the candidate what to learn next!), `match_tier`, and a plain-English `match_explanation`.
# MAGIC 3. **`workspace.jm_gold.app_swipes`** — a starter table for storing right/left swipes from both sides in the SwipeHire app (Part 6).

# COMMAND ----------

# I import Python standard libraries for deterministic synthetic data generation and timestamps
import random
from datetime import datetime, timezone

# I import PySpark schema types to write clean, strongly typed Delta tables
from pyspark.sql.types import (
    ArrayType,
    BooleanType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

# I fix the random seed so my 30 synthetic candidates are 100% reproducible on every run
random.seed(42)

CREATED_AT = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# COMMAND ----------

# ==============================================================================
# 1. Build Candidate Profiles (My Real Profile + 30 Synthetic Personas)
# ==============================================================================

# First, I define my own real profile as the featured Job Seeker in SwipeHire!
ROSI_PROFILE = {
    "candidate_id": "CAND-ROSI",
    "full_name": "Rosi (My Profile)",
    "headline": "Junior / Mid Data Engineer — IronHack Graduate",
    "target_role_category": "Data Engineering",
    "seniority": "Junior",
    "years_experience": 2,
    "country": "Spain",
    "timezone": "UTC+1 (CET)",
    "preferred_work_modes": ["remote", "hybrid"],
    "min_salary_eur_yr": 42000.0,
    "skills": [
        "Python", "SQL", "Apache Spark", "Databricks", "Delta Lake",
        "Snowflake", "Apache NiFi", "Apache Airflow", "Docker", "Pandas",
        "ETL / ELT", "Data Modeling", "Data Warehousing", "Git",
        "REST API", "Power BI", "Streamlit",
    ],
    "bio": "Data Engineering graduate passionate about building end-to-end Medallion lakehouse pipelines with Apache NiFi, Spark, Databricks, SQL, and Docker.",
    "is_synthetic": False,
    "created_at": CREATED_AT,
}

# Next, I define realistic building blocks to generate 30 diverse synthetic candidates
# (Using transparent synthetic data protects privacy while letting recruiters test SwipeHire!)
FIRST_NAMES = [
    "Elena", "Lucas", "Sofia", "Mateo", "Hannah", "Liam", "Clara", "Noah",
    "Marta", "Daniel", "Nadia", "Oliver", "Ines", "Gabriel", "Maya", "Hugo",
    "Priya", "Tobias", "Camila", "Victor", "Aisha", "Felix", "Laura", "Diego",
    "Amelie", "Kacper", "Beatriz", "Samir", "Freya", "Andres",
]
LAST_NAMES = [
    "Garcia", "Mueller", "Patel", "Silva", "Kowalski", "Dupont", "Rossi", "Smith",
    "Lopez", "Weber", "Alvarez", "Novak", "Fernandez", "Bauer", "Costa", "Jensen",
    "Martinez", "Schneider", "Vargas", "Lindholm", "Moreau", "Keller", "Ruiz", "Ivanov",
    "Santos", "Wagner", "Torres", "Okafor", "Berg", "Navarro",
]

LOCATIONS = [
    ("Spain", "UTC+1 (CET)"),
    ("Germany", "UTC+1 (CET)"),
    ("United Kingdom", "UTC+0 (GMT)"),
    ("France", "UTC+1 (CET)"),
    ("Netherlands", "UTC+1 (CET)"),
    ("Poland", "UTC+1 (CET)"),
    ("Portugal", "UTC+0 (WET)"),
    ("United States", "UTC-5 (EST)"),
    ("Canada", "UTC-5 (EST)"),
    ("Mexico", "UTC-6 (CST)"),
    ("Brazil", "UTC-3 (BRT)"),
]

# Each persona template defines realistic core + optional skills drawn from our real Gold taxonomy
PERSONA_TEMPLATES = [
    {
        "role": "Data Engineering",
        "titles": ["Data Engineer", "Analytics & Data Engineer", "Cloud Data Engineer", "Platform Data Engineer"],
        "core_skills": ["Python", "SQL", "ETL / ELT", "Git"],
        "pool_skills": [
            "Apache Spark", "Databricks", "Snowflake", "dbt", "Apache Airflow",
            "Apache Kafka", "Apache NiFi", "AWS", "GCP", "Azure", "Docker",
            "Kubernetes", "Terraform", "Data Modeling", "Data Warehousing",
            "PostgreSQL", "Delta Lake", "BigQuery", "Redshift", "CI/CD", "Linux",
        ],
    },
    {
        "role": "Data Analytics & BI",
        "titles": ["Analytics Engineer", "Senior Data Analyst", "BI Developer", "Product Data Analyst"],
        "core_skills": ["SQL", "Python", "Data Modeling"],
        "pool_skills": [
            "dbt", "Power BI", "Tableau", "Looker", "Snowflake", "BigQuery",
            "Pandas", "Excel", "ETL / ELT", "Data Warehousing", "PostgreSQL",
            "Git", "Streamlit", "AWS", "GCP",
        ],
    },
    {
        "role": "Data Science & AI",
        "titles": ["Machine Learning Engineer", "Data Scientist", "AI / LLM Engineer", "Applied ML Engineer"],
        "core_skills": ["Python", "Machine Learning", "SQL"],
        "pool_skills": [
            "LLMs / GenAI", "PyTorch", "TensorFlow", "Scikit-learn", "Pandas",
            "Apache Spark", "Databricks", "Docker", "AWS", "GCP", "FastAPI",
            "REST API", "Git", "Kubernetes", "ETL / ELT",
        ],
    },
    {
        "role": "Software & Cloud Engineering",
        "titles": ["Backend Engineer", "Cloud Platform Engineer", "Full-Stack Data Developer"],
        "core_skills": ["Python", "Git", "Docker", "REST API"],
        "pool_skills": [
            "SQL", "PostgreSQL", "AWS", "GCP", "Kubernetes", "Terraform",
            "CI/CD", "Linux", "TypeScript", "JavaScript", "React", "FastAPI",
            "Java", "Go", "Redis", "MongoDB", "Apache Kafka",
        ],
    },
]

SENIORITY_CONFIG = [
    ("Junior",           (1, 2),  (36000, 52000),  (4, 6)),
    ("Mid",              (3, 5),  (55000, 82000),  (6, 9)),
    ("Senior",           (6, 9),  (85000, 130000), (8, 12)),
    ("Lead / Principal", (10, 14), (120000, 175000), (10, 14)),
]

WORK_MODE_PREFS = [
    ["remote"],
    ["remote", "hybrid"],
    ["remote", "hybrid"],
    ["hybrid", "on-site"],
    ["remote", "hybrid", "on-site"],
]

candidates = [ROSI_PROFILE]

for idx in range(1, 31):
    # I weight personas so ~60% are Data Engineers / Analytics / DS&AI matching our job market focus
    persona = random.choices(PERSONA_TEMPLATES, weights=[45, 25, 20, 10], k=1)[0]
    sen_label, exp_range, sal_range, extra_k_range = random.choices(
        SENIORITY_CONFIG, weights=[20, 35, 30, 15], k=1
    )[0]

    country, tz = random.choice(LOCATIONS)
    pref_modes = random.choice(WORK_MODE_PREFS)
    years_exp = random.randint(*exp_range)
    min_sal = float(round(random.randint(*sal_range) / 1000) * 1000)

    extra_k = min(len(persona["pool_skills"]), random.randint(*extra_k_range))
    skills = sorted(set(persona["core_skills"] + random.sample(persona["pool_skills"], extra_k)))
    title_base = random.choice(persona["titles"])
    headline = f"{sen_label} {title_base}" if sen_label not in title_base else title_base
    full_name = f"{FIRST_NAMES[idx - 1]} {LAST_NAMES[idx - 1]}"
    bio = (
        f"{headline} based in {country} ({years_exp}+ yrs exp) specializing in "
        f"{', '.join(skills[:5])}. Open to {' / '.join(pref_modes)} opportunities."
    )

    candidates.append({
        "candidate_id": f"CAND-{idx:03d}",
        "full_name": full_name,
        "headline": headline,
        "target_role_category": persona["role"],
        "seniority": sen_label,
        "years_experience": years_exp,
        "country": country,
        "timezone": tz,
        "preferred_work_modes": pref_modes,
        "min_salary_eur_yr": min_sal,
        "skills": skills,
        "bio": bio,
        "is_synthetic": True,
        "created_at": CREATED_AT,
    })

print(f"Prepared {len(candidates)} candidate profiles (1 real profile + {len(candidates) - 1} synthetic).")

# COMMAND ----------

# ==============================================================================
# 2. Write workspace.jm_gold.dim_candidate
# ==============================================================================

CANDIDATE_SCHEMA = StructType([
    StructField("candidate_id", StringType(), False),
    StructField("full_name", StringType(), False),
    StructField("headline", StringType(), False),
    StructField("target_role_category", StringType(), False),
    StructField("seniority", StringType(), False),
    StructField("years_experience", IntegerType(), False),
    StructField("country", StringType(), False),
    StructField("timezone", StringType(), False),
    StructField("preferred_work_modes", ArrayType(StringType()), False),
    StructField("min_salary_eur_yr", DoubleType(), True),
    StructField("skills", ArrayType(StringType()), False),
    StructField("bio", StringType(), True),
    StructField("is_synthetic", BooleanType(), False),
    StructField("created_at", StringType(), False),
])

cand_rows = [tuple(c[f.name] for f in CANDIDATE_SCHEMA.fields) for c in candidates]
df_candidates = spark.createDataFrame(cand_rows, schema=CANDIDATE_SCHEMA)

(
    df_candidates.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("workspace.jm_gold.dim_candidate")
)

print(f"✅ Saved {df_candidates.count()} rows to workspace.jm_gold.dim_candidate")

# COMMAND ----------

# ==============================================================================
# 3. Transparent 100-Point Two-Sided Matching Engine
# ==============================================================================
# Scoring Breakdown (easy to explain in interviews & to both job seekers and recruiters!):
#   - 60 pts: Skill Overlap (matching_skills / job_skills)
#   - 20 pts: Work Mode Compatibility (remote / hybrid / on-site)
#   - 10 pts: Seniority Alignment (exact or close experience level)
#   - 10 pts: Salary Fit (job's normalised EUR salary vs candidate's minimum target)

SENIORITY_ORDER = {
    "Junior": 1,
    "Mid": 2,
    "Senior": 3,
    "Lead / Principal": 4,
}


def compute_match(cand: dict, job: dict) -> dict:
    """
    I compute a transparent 0–100 match score and plain-English explanation
    between one candidate profile and one live job posting.
    """
    cand_skills = set(cand["skills"] or [])
    job_skills = list(job["skills"] or [])
    job_skill_set = set(job_skills)

    matching = sorted(cand_skills.intersection(job_skill_set))
    missing = sorted(job_skill_set.difference(cand_skills))

    # --- A) Skill Overlap Score (60 points max) ---
    if len(job_skill_set) > 0:
        skill_ratio = len(matching) / len(job_skill_set)
        skill_score = round(skill_ratio * 60.0, 1)
    else:
        # If a posting didn't mention explicit skills, give a neutral role-based baseline
        skill_score = 25.0 if cand["target_role_category"] == job["role_category"] else 10.0

    # --- B) Work Mode Fit (20 points max) ---
    pref_modes = set(cand["preferred_work_modes"] or [])
    job_mode = job["work_mode"]
    if job_mode in pref_modes:
        work_mode_score = 20.0
        mode_note = f"Work mode fits ({job_mode})"
    elif job_mode == "hybrid" or "hybrid" in pref_modes:
        work_mode_score = 10.0
        mode_note = f"Partial work-mode fit ({job_mode})"
    else:
        work_mode_score = 0.0
        mode_note = f"Work mode mismatch ({job_mode})"

    # --- C) Seniority Alignment (10 points max) ---
    c_rank = SENIORITY_ORDER.get(cand["seniority"])
    j_rank = SENIORITY_ORDER.get(job["seniority"])
    if j_rank is None or c_rank is None:
        seniority_score = 7.0
        sen_note = "Seniority flexible"
    else:
        diff = abs(c_rank - j_rank)
        if diff == 0:
            seniority_score = 10.0
            sen_note = f"Exact seniority match ({job['seniority']})"
        elif diff == 1:
            seniority_score = 6.0
            sen_note = f"Close seniority ({job['seniority']})"
        else:
            seniority_score = 2.0
            sen_note = f"Seniority stretch ({job['seniority']})"

    # --- D) Salary Fit (10 points max) ---
    job_sal = job["salary_mid_eur_yr"]
    cand_min = cand["min_salary_eur_yr"]
    if job_sal is None or cand_min is None:
        salary_score = 7.0
        sal_note = "Salary undisclosed"
    elif job_sal >= cand_min:
        salary_score = 10.0
        sal_note = f"Salary meets target (€{int(job_sal):,}/yr)"
    elif job_sal >= cand_min * 0.85:
        salary_score = 6.0
        sal_note = f"Salary slightly below target (€{int(job_sal):,}/yr)"
    else:
        salary_score = 2.0
        sal_note = f"Salary below target (€{int(job_sal):,}/yr)"

    total_score = int(round(skill_score + work_mode_score + seniority_score + salary_score))
    total_score = max(0, min(100, total_score))

    if total_score >= 75:
        tier = "Strong Match"
    elif total_score >= 55:
        tier = "Good Match"
    elif total_score >= 35:
        tier = "Potential Match"
    else:
        tier = "Low Match"

    if matching:
        skill_note = f"Matches {len(matching)}/{len(job_skill_set)} skills ({', '.join(matching[:5])})"
    else:
        skill_note = "No overlapping core skills listed"

    explanation = f"{skill_note}. {mode_note}; {sen_note}; {sal_note}."

    return {
        "candidate_id": cand["candidate_id"],
        "candidate_name": cand["full_name"],
        "candidate_headline": cand["headline"],
        "candidate_seniority": cand["seniority"],
        "job_id": job["job_id"],
        "job_title": job["title"],
        "company_name": job["company_name"],
        "role_category": job["role_category"],
        "is_data_role": job["is_data_role"],
        "work_mode": job["work_mode"],
        "job_seniority": job["seniority"],
        "country": job["country"],
        "salary_mid_eur_yr": job["salary_mid_eur_yr"],
        "source_name": job["source_name"],
        "job_url": job["job_url"],
        "match_score": total_score,
        "skill_score": float(skill_score),
        "work_mode_score": float(work_mode_score),
        "seniority_score": float(seniority_score),
        "salary_score": float(salary_score),
        "match_tier": tier,
        "matching_skills": matching,
        "missing_skills": missing,
        "matching_skill_count": len(matching),
        "missing_skill_count": len(missing),
        "match_explanation": explanation,
        "scored_at": CREATED_AT,
    }


# I load all live Gold job postings that either are Data Roles OR have >= 2 extracted skills
# (focusing SwipeHire on rich, matchable tech & data postings!)
jobs_df = spark.sql("""
    SELECT
        job_id, title, company_name, role_category, is_data_role, work_mode,
        seniority, country, salary_mid_eur_yr, skills, source_name, job_url
    FROM workspace.jm_gold.fact_job_posting
    WHERE is_data_role = true OR skill_count >= 2
""")
jobs_list = [r.asDict() for r in jobs_df.collect()]
print(f"Scoring {len(candidates)} candidates against {len(jobs_list)} matchable jobs...")

# I compute scores and keep the top 60 matches per candidate (keeps Gold fast & lean for SwipeHire!)
all_matches = []
for cand in candidates:
    cand_scores = [compute_match(cand, job) for job in jobs_list]
    cand_scores.sort(key=lambda x: (x["match_score"], x["matching_skill_count"], 1 if x["is_data_role"] else 0), reverse=True)
    all_matches.extend(cand_scores[:60])

print(f"Generated {len(all_matches)} top ranked candidate-job matches.")

# COMMAND ----------

# ==============================================================================
# 4. Write workspace.jm_gold.fact_job_candidate_match & Starter app_swipes Table
# ==============================================================================

MATCH_SCHEMA = StructType([
    StructField("candidate_id", StringType(), False),
    StructField("candidate_name", StringType(), False),
    StructField("candidate_headline", StringType(), False),
    StructField("candidate_seniority", StringType(), False),
    StructField("job_id", StringType(), False),
    StructField("job_title", StringType(), False),
    StructField("company_name", StringType(), False),
    StructField("role_category", StringType(), False),
    StructField("is_data_role", BooleanType(), False),
    StructField("work_mode", StringType(), False),
    StructField("job_seniority", StringType(), True),
    StructField("country", StringType(), True),
    StructField("salary_mid_eur_yr", DoubleType(), True),
    StructField("source_name", StringType(), False),
    StructField("job_url", StringType(), True),
    StructField("match_score", IntegerType(), False),
    StructField("skill_score", DoubleType(), False),
    StructField("work_mode_score", DoubleType(), False),
    StructField("seniority_score", DoubleType(), False),
    StructField("salary_score", DoubleType(), False),
    StructField("match_tier", StringType(), False),
    StructField("matching_skills", ArrayType(StringType()), False),
    StructField("missing_skills", ArrayType(StringType()), False),
    StructField("matching_skill_count", IntegerType(), False),
    StructField("missing_skill_count", IntegerType(), False),
    StructField("match_explanation", StringType(), False),
    StructField("scored_at", StringType(), False),
])

match_rows = [tuple(m[f.name] for f in MATCH_SCHEMA.fields) for m in all_matches]
df_matches = spark.createDataFrame(match_rows, schema=MATCH_SCHEMA)

(
    df_matches.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("workspace.jm_gold.fact_job_candidate_match")
)

# I also create the app_swipes table (if it doesn't exist yet) so SwipeHire in Part 6
# can record right/left swipes from both Job Seekers and Recruiters and detect mutual matches!
spark.sql("""
    CREATE TABLE IF NOT EXISTS workspace.jm_gold.app_swipes (
        swipe_id      STRING,
        actor_role    STRING,
        candidate_id  STRING,
        job_id        STRING,
        direction     STRING,
        swiped_at     STRING
    ) USING DELTA
    COMMENT 'SwipeHire user swipe events (job_seeker / recruiter -> right / left)'
""")

print(f"✅ Saved {df_matches.count()} rows to workspace.jm_gold.fact_job_candidate_match")
print("✅ Ready table workspace.jm_gold.app_swipes")

# COMMAND ----------

# I preview my own top 10 matched jobs (CAND-ROSI) to verify the match engine feels realistic!
display(spark.sql("""
    SELECT
        match_score,
        match_tier,
        job_title,
        company_name,
        work_mode,
        country,
        salary_mid_eur_yr,
        array_join(matching_skills, ', ') AS matching_skills,
        array_join(missing_skills, ', ')  AS missing_skills,
        match_explanation
    FROM workspace.jm_gold.fact_job_candidate_match
    WHERE candidate_id = 'CAND-ROSI'
    ORDER BY match_score DESC, matching_skill_count DESC
    LIMIT 10
"""))

# COMMAND ----------

# I also check the overall distribution of match tiers across all candidates
display(spark.sql("""
    SELECT
        match_tier,
        COUNT(*) AS match_pairs,
        ROUND(AVG(match_score), 1) AS avg_score
    FROM workspace.jm_gold.fact_job_candidate_match
    GROUP BY match_tier
    ORDER BY avg_score DESC
"""))
