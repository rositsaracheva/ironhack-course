# Databricks notebook source
# MAGIC %md
# MAGIC # Part 2 — Step 2: Silver Layer Transformation (Clean, Deduplicate & Enrich)
# MAGIC
# MAGIC **Project:** Job Market Analytics Pipeline for Data Engineers (*SwipeHire*)
# MAGIC
# MAGIC **What I am doing in this notebook:**
# MAGIC I read the 4 untouched raw Bronze Delta tables from `workspace.jm_bronze`, parse each API's JSON format into one unified schema, and apply all my data-cleaning and enrichment rules:
# MAGIC 1. **HTML cleaning:** strip HTML tags and decode HTML entities (`&amp;`, `&nbsp;`, etc.) from job descriptions.
# MAGIC 2. **Work mode derivation (`work_mode`):** classify every job as `remote`, `hybrid`, or `on-site` so users can filter by work mode in the dashboard and SwipeHire app.
# MAGIC 3. **Role classification (`is_data_role`, `role_category`):** identify Data Engineering, Data Science & AI, and Data Analytics & BI roles alongside broader software/tech jobs.
# MAGIC 4. **Seniority normalisation:** map messy titles/levels into clean buckets (`Junior`, `Mid`, `Senior`, `Lead / Principal`, `Unspecified`).
# MAGIC 5. **Salary normalisation to annual EUR (`salary_min_eur_yr`, `salary_max_eur_yr`, `salary_mid_eur_yr`):** convert hourly (`× 2,080`) and monthly (`× 12`) salaries to annual, convert currencies (`USD`, `GBP`, `CAD`, `SGD`, `PLN`, etc.) to `EUR`, and drop invalid values (`<= 0` or unrealistic outliers).
# MAGIC 6. **Skill extraction:** match 50+ curated Data Engineering & Tech skills using word-boundary regexes across the job title, tags, and cleaned description.
# MAGIC 7. **Deduplication:** remove duplicates within a source and across sources (keeping the richest record when the same company + title appears twice).
# MAGIC
# MAGIC **Outputs written to `workspace.jm_silver`:**
# MAGIC - `workspace.jm_silver.jobs_clean` — one clean, enriched row per unique job posting
# MAGIC - `workspace.jm_silver.job_skills` — one row per `(job_id, skill_name, skill_category)` for analytics & matching

# COMMAND ----------

# I import Python standard libraries for JSON parsing, HTML unescaping, regex matching, hashing, and dates
import hashlib
import html
import json
import re
from datetime import datetime, timezone

# I import PySpark SQL functions and explicit data types for clean Delta tables
from pyspark.sql import functions as F
from pyspark.sql.types import (
    ArrayType,
    BooleanType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

# COMMAND ----------

# ==============================================================================
# 1. Reference Dictionaries (Currencies, Skills Taxonomy, Country Normalisation)
# ==============================================================================

# Approximate exchange rates to EUR so I can compare salaries across countries on one scale
FX_TO_EUR = {
    "EUR": 1.00,
    "USD": 0.92,
    "GBP": 1.17,
    "CAD": 0.66,
    "AUD": 0.60,
    "CHF": 1.05,
    "SGD": 0.69,
    "PLN": 0.23,
    "SEK": 0.087,
    "NOK": 0.085,
    "DKK": 0.134,
    "INR": 0.011,
    "MXN": 0.046,
    "BRL": 0.16,
}

# I define a curated taxonomy of 50+ Data Engineering & Tech skills grouped by category.
# Each entry maps: (clean_skill_name, skill_category, compiled_regex_pattern)
# Using word boundaries (\b) prevents false matches like matching "R" inside "Docker" or "Go" inside "Google".
RAW_SKILL_PATTERNS = [
    # --- Programming Languages ---
    ("Python", "Language", r"\bpython\b"),
    ("SQL", "Language", r"\bsql\b"),
    ("Scala", "Language", r"\bscala\b"),
    ("Java", "Language", r"\bjava\b(?!script)"),
    ("Go", "Language", r"\bgolang\b|\bgo\s+(?:developer|engineer|programming)\b"),
    ("R", "Language", r"(?:^|[\s,/(])r(?:[\s,/)]|$)(?=.*\b(?:python|sql|statistics|analytics|data)\b)"),
    ("Bash / Shell", "Language", r"\bbash\b|\bshell\s+script"),
    ("TypeScript", "Language", r"\btypescript\b"),
    ("JavaScript", "Language", r"\bjavascript\b"),
    # --- Big Data & Data Engineering ---
    ("Apache Spark", "Data Engineering", r"\b(?:apache\s+)?spark\b|\bpyspark\b"),
    ("Databricks", "Data Engineering", r"\bdatabricks\b"),
    ("Delta Lake", "Data Engineering", r"\bdelta\s+lake\b"),
    ("Apache Iceberg", "Data Engineering", r"\biceberg\b"),
    ("Apache Airflow", "Data Engineering", r"\bairflow\b"),
    ("dbt", "Data Engineering", r"\bdbt\b"),
    ("Apache Kafka", "Data Engineering", r"\bkafka\b"),
    ("Apache NiFi", "Data Engineering", r"\bnifi\b"),
    ("Apache Flink", "Data Engineering", r"\bflink\b"),
    ("Hadoop", "Data Engineering", r"\bhadoop\b|\bhdfs\b"),
    ("ETL / ELT", "Data Engineering", r"\betl\b|\belt\b|\bdata\s+pipeline"),
    ("Data Warehousing", "Data Engineering", r"\bdata\s+warehous|\blakehouse\b|\bstar\s+schema\b"),
    ("Data Modeling", "Data Engineering", r"\bdata\s+model"),
    ("Pandas", "Data Engineering", r"\bpandas\b"),
    ("Polars", "Data Engineering", r"\bpolars\b"),
    # --- Cloud & Warehouses ---
    ("Snowflake", "Cloud & Warehouse", r"\bsnowflake\b"),
    ("BigQuery", "Cloud & Warehouse", r"\bbigquery\b"),
    ("Redshift", "Cloud & Warehouse", r"\bredshift\b"),
    ("AWS", "Cloud & Warehouse", r"\baws\b|\bamazon\s+web\s+services\b|\bs3\b|\bglue\b|\bemr\b"),
    ("Azure", "Cloud & Warehouse", r"\bazure\b|\bsynapse\b|\bdata\s+factory\b"),
    ("GCP", "Cloud & Warehouse", r"\bgcp\b|\bgoogle\s+cloud\b"),
    # --- Databases ---
    ("PostgreSQL", "Database", r"\bpostgres(?:ql)?\b"),
    ("MySQL", "Database", r"\bmysql\b"),
    ("MongoDB", "Database", r"\bmongodb\b"),
    ("Redis", "Database", r"\bredis\b"),
    ("Elasticsearch", "Database", r"\belasticsearch\b"),
    ("ClickHouse", "Database", r"\bclickhouse\b"),
    ("Oracle DB", "Database", r"\boracle\b"),
    ("SQL Server", "Database", r"\bsql\s+server\b|\bmssql\b"),
    # --- DevOps & Infrastructure ---
    ("Docker", "DevOps & Infra", r"\bdocker\b"),
    ("Kubernetes", "DevOps & Infra", r"\bkubernetes\b|\bk8s\b"),
    ("Terraform", "DevOps & Infra", r"\bterraform\b"),
    ("Git", "DevOps & Infra", r"\bgit\b|\bgithub\b|\bgitlab\b"),
    ("CI/CD", "DevOps & Infra", r"\bci/cd\b|\bci-cd\b|\bgithub\s+actions\b|\bjenkins\b"),
    ("Linux", "DevOps & Infra", r"\blinux\b"),
    # --- BI & Visualization ---
    ("Power BI", "BI & Analytics", r"\bpower\s*bi\b"),
    ("Tableau", "BI & Analytics", r"\btableau\b"),
    ("Looker", "BI & Analytics", r"\blooker\b"),
    ("Excel", "BI & Analytics", r"\bexcel\b"),
    ("Streamlit", "BI & Analytics", r"\bstreamlit\b"),
    # --- AI & Machine Learning ---
    ("Machine Learning", "AI & ML", r"\bmachine\s+learning\b|\bmlops\b"),
    ("LLMs / GenAI", "AI & ML", r"\bllm\b|\bllms\b|\bgenerative\s+ai\b|\bgenai\b|\brag\b|\bopenai\b|\blangchain\b"),
    ("PyTorch", "AI & ML", r"\bpytorch\b"),
    ("TensorFlow", "AI & ML", r"\btensorflow\b"),
    ("Scikit-learn", "AI & ML", r"\bscikit-learn\b|\bsklearn\b"),
    # --- Web & APIs ---
    ("REST API", "Web & APIs", r"\brest\s*api|\brestful\b|\bapis?\b"),
    ("FastAPI", "Web & APIs", r"\bfastapi\b"),
    ("React", "Web & APIs", r"\breact(?:\.js|js)?\b"),
]

COMPILED_SKILLS = [
    (name, cat, re.compile(pattern, re.IGNORECASE))
    for name, cat, pattern in RAW_SKILL_PATTERNS
]

# COMMAND ----------

# ==============================================================================
# 2. Helper Cleaning & Enrichment Functions
# ==============================================================================

def clean_html(raw_text: str) -> str:
    """
    I strip HTML tags, unescape HTML entities (&amp;, &nbsp;, etc.), and collapse
    extra whitespace so job descriptions are readable plain text.
    """
    if not raw_text:
        return ""
    text = html.unescape(str(raw_text))
    # Replace block tags with spaces so words don't get glued together
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def make_job_id(source_name: str, source_job_id: str, title: str, company: str) -> str:
    """
    I create a deterministic SHA-256 hash ID (first 16 hex chars) so every job
    has a short, stable primary key across re-runs.
    """
    raw_key = f"{source_name}|{source_job_id or (title + '|' + company)}".lower().strip()
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:16]


def parse_timestamp_to_date(value) -> str:
    """
    I normalise mixed date formats (Unix timestamps like 1796034656 or ISO strings
    like '2026-11-30T03:40:40+00:00') into a clean UTC date string 'YYYY-MM-DD'.
    """
    if value is None or value == "":
        return None
    try:
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()):
            ts = float(value)
            # If timestamp is in milliseconds, convert to seconds
            if ts > 1e12:
                ts = ts / 1000.0
            return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
        s = str(value).strip()
        # Extract leading YYYY-MM-DD from ISO timestamps
        m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
        if m:
            return m.group(1)
    except Exception:
        return None
    return None


def derive_work_mode(source_name: str, remote_flag, title: str, description: str, location: str) -> str:
    """
    I derive a consistent work_mode ('remote', 'hybrid', 'on-site') from both
    structured API flags and text clues so the dashboard and SwipeHire app can
    offer a clean work-mode filter.
    """
    combined = f"{title} {location} {description[:2500]}".lower()
    mentions_hybrid = bool(re.search(r"\bhybrid\b|\bteilweise\s+remote\b|\bhome\s*office\b", combined))
    mentions_fully_remote = bool(re.search(r"\b(?:100%|fully)\s+remote\b|\bremote[\s-]first\b|\bremote[\s-]only\b", combined))

    if source_name in ("jobicy", "remoteok", "himalayas"):
        # These 3 boards specialize in remote roles; only re-label as hybrid if explicitly hybrid and not 100% remote
        if mentions_hybrid and not mentions_fully_remote:
            return "hybrid"
        return "remote"

    # Arbeitnow includes on-site, hybrid, and remote jobs across Europe
    if remote_flag is True:
        return "hybrid" if (mentions_hybrid and not mentions_fully_remote) else "remote"
    if mentions_hybrid:
        return "hybrid"
    if mentions_fully_remote:
        return "remote"
    return "on-site"


def derive_seniority(title: str, raw_level: str) -> str:
    """
    I normalise messy job levels and title prefixes into 5 clean seniority buckets.
    """
    text = f"{title} {raw_level or ''}".lower()
    if re.search(r"\b(staff|principal|lead|head|director|vp|manager|architect|chief)\b", text):
        return "Lead / Principal"
    if re.search(r"\b(senior|sr\.?|iii|iv)\b", text):
        return "Senior"
    if re.search(r"\b(junior|jr\.?|intern|internship|entry[\s-]level|graduate|trainee|working student|werkstudent)\b", text):
        return "Junior"
    if re.search(r"\b(mid[\s-]?level|mid|ii|experienced|professional|regular)\b", text):
        return "Mid"
    return "Unspecified"


def classify_role(title: str, tags_text: str) -> tuple:
    """
    I classify every job into (is_data_role, role_category) using the title and tags.
    Keeping all jobs while flagging data roles lets users toggle 'Data Roles Only'
    or browse the entire tech job market.
    """
    t = title.lower()
    combined = f"{title} {tags_text}".lower()

    if re.search(r"\b(data\s+engineer|analytics\s+engineer|etl|elt|data\s+platform|data\s+infra|data\s+architect|data\s+warehouse|dataops|big\s+data|spark|databricks|snowflake|database\s+engineer)\b", t):
        return True, "Data Engineering"
    if re.search(r"\b(data\s+scien|machine\s+learning|ml\s+engineer|ai\s+engineer|llm|nlp|deep\s+learning|computer\s+vision|ai\s+trainer|research\s+scientist)\b", t):
        return True, "Data Science & AI"
    if re.search(r"\b(data\s+analyst|business\s+intelligence|\bbi\b|analytics|reporting\s+analyst|data\s+quality|data\s+governance|data\s+privacy|data\s+manager|data\s+specialist)\b", t):
        return True, "Data Analytics & BI"
    # Secondary check on tags/categories for data engineering roles with generic titles
    if re.search(r"\b(data-engineer|data engineering|data science|analytics engineer|business intelligence)\b", combined):
        return True, "Data Engineering"
    if re.search(r"\b(software|backend|frontend|full[\s-]?stack|devops|cloud|sre|platform|mobile|ios|android|qa|security|developer|engineer|programmer)\b", t):
        return False, "Software & Cloud Engineering"
    return False, "Other Tech & Business"


def normalise_employment_type(raw_type: str) -> str:
    """
    I standardise employment type values across all 4 APIs.
    """
    s = (raw_type or "").lower()
    if "contract" in s or "freelance" in s:
        return "Contract"
    if "part" in s:
        return "Part-Time"
    if "intern" in s or "werkstudent" in s or "student" in s:
        return "Internship"
    if "full" in s or "permanent" in s or "unbefristet" in s:
        return "Full-Time"
    return "Full-Time"


def normalise_country(source_name: str, location_raw: str) -> str:
    """
    I map messy location strings into clean countries or regions for map & geography charts.
    """
    loc = (location_raw or "").strip()
    low = loc.lower()
    if not loc or low in ("anywhere", "worldwide", "global", "remote", "worldwide / remote"):
        return "Worldwide"
    if "usa" in low or "united states" in low or re.search(r"\b(us|california|new york|texas|san francisco|seattle)\b", low):
        return "United States"
    if "uk" in low or "united kingdom" in low or "london" in low or "glasgow" in low or "manchester" in low:
        return "United Kingdom"
    if "canada" in low or "ontario" in low or "toronto" in low:
        return "Canada"
    if "spain" in low or "madrid" in low or "barcelona" in low or "valencia" in low:
        return "Spain"
    if "germany" in low or "deutschland" in low or any(c in low for c in ("berlin", "munich", "münchen", "hamburg", "frankfurt", "cologne", "köln", "stuttgart", "düsseldorf", "leipzig", "dresden", "bonn", "weßling")):
        return "Germany"
    if "france" in low or "paris" in low:
        return "France"
    if "netherlands" in low or "amsterdam" in low:
        return "Netherlands"
    if "poland" in low or "warsaw" in low:
        return "Poland"
    if "mexico" in low:
        return "Mexico"
    if "india" in low:
        return "India"
    if "europe" in low or "emea" in low or "eu" in low:
        return "Europe"
    if "latam" in low or "latin america" in low:
        return "LATAM"
    if source_name == "arbeitnow":
        # Arbeitnow is a German/European job board; unrecognized German city names map to Germany
        return "Germany"
    # Fall back to first comma-separated token cleanly capitalized
    return loc.split(",")[0].strip()[:40]


def normalise_salary_to_eur_yr(sal_min, sal_max, currency: str, period: str) -> tuple:
    """
    I convert raw min/max salaries to annual EUR so salaries from every source
    and currency can be compared fairly on one scale.
    Returns (min_eur_yr, max_eur_yr, mid_eur_yr).
    """
    def to_float(v):
        if v is None or v == "":
            return None
        try:
            f = float(v)
            return f if f > 0 else None
        except Exception:
            return None

    lo = to_float(sal_min)
    hi = to_float(sal_max)
    if lo is None and hi is None:
        return None, None, None

    # Default currency to USD when salary exists but currency is omitted (e.g. RemoteOK)
    cur = (currency or "USD").strip().upper()
    fx = FX_TO_EUR.get(cur)
    if fx is None:
        return None, None, None

    # Convert period to annual multiplier (hourly = 40h * 52w = 2080, monthly = 12)
    per = (period or "yearly").strip().lower()
    if "hour" in per:
        mult = 2080.0
    elif "month" in per:
        mult = 12.0
    elif "week" in per:
        mult = 52.0
    elif "day" in per:
        mult = 260.0
    else:
        mult = 1.0

    lo_eur = round(lo * mult * fx, 2) if lo is not None else None
    hi_eur = round(hi * mult * fx, 2) if hi is not None else None

    # Sanity filter: drop clearly broken salary numbers (< €5,000/yr or > €1,000,000/yr)
    if lo_eur is not None and not (5000 <= lo_eur <= 1000000):
        lo_eur = None
    if hi_eur is not None and not (5000 <= hi_eur <= 1000000):
        hi_eur = None

    if lo_eur is not None and hi_eur is not None:
        if lo_eur > hi_eur:
            lo_eur, hi_eur = hi_eur, lo_eur
        mid_eur = round((lo_eur + hi_eur) / 2.0, 2)
    else:
        mid_eur = lo_eur or hi_eur

    return lo_eur, hi_eur, mid_eur


def extract_skills(title: str, tags_text: str, description_clean: str) -> list:
    """
    I scan the job title, tags, and cleaned description against my 50+ skill
    taxonomy and return a deduplicated, sorted list of (skill_name, skill_category).
    """
    haystack = f"{title} {tags_text} {description_clean}"
    found = []
    seen = set()
    for skill_name, skill_cat, regex in COMPILED_SKILLS:
        if regex.search(haystack) and skill_name not in seen:
            seen.add(skill_name)
            found.append((skill_name, skill_cat))
    return found

# COMMAND ----------

# ==============================================================================
# 3. Source-Specific Bronze Parsers → One Unified Silver Schema
# ==============================================================================

def parse_bronze_row(source_name: str, source_job_id: str, source_file: str, ingested_at: str, raw_payload: str) -> dict:
    """
    I unpack one raw JSON payload from any of my 4 Bronze tables and map its
    fields into one unified, clean dictionary for the Silver layer.
    """
    j = json.loads(raw_payload)

    if source_name == "jobicy":
        title = (j.get("jobTitle") or "").strip()
        company = (j.get("companyName") or "Unknown").strip()
        company_logo = j.get("companyLogo") or ""
        location_raw = j.get("jobGeo") or "Worldwide"
        remote_flag = True
        emp_raw = ", ".join(j.get("jobType") or []) if isinstance(j.get("jobType"), list) else str(j.get("jobType") or "")
        level_raw = j.get("jobLevel") or ""
        tags_list = j.get("jobIndustry") or []
        desc_clean = clean_html(j.get("jobDescription") or j.get("jobExcerpt") or "")
        sal_min = j.get("salaryMin")
        sal_max = j.get("salaryMax")
        sal_cur = j.get("salaryCurrency")
        sal_per = j.get("salaryPeriod")
        job_url = j.get("url") or ""
        pub_date = parse_timestamp_to_date(j.get("pubDate"))

    elif source_name == "remoteok":
        title = (j.get("position") or "").strip()
        company = (j.get("company") or "Unknown").strip()
        company_logo = j.get("company_logo") or j.get("logo") or ""
        location_raw = j.get("location") or "Worldwide"
        remote_flag = True
        emp_raw = "Full-Time"
        level_raw = ""
        tags_list = j.get("tags") or []
        desc_clean = clean_html(j.get("description") or "")
        sal_min = j.get("salary_min")
        sal_max = j.get("salary_max")
        # RemoteOK provides annual USD salaries (0 means not disclosed)
        sal_cur = "USD" if (sal_min or sal_max) else None
        sal_per = "yearly" if (sal_min or sal_max) else None
        job_url = j.get("url") or j.get("apply_url") or ""
        pub_date = parse_timestamp_to_date(j.get("date") or j.get("epoch"))

    elif source_name == "arbeitnow":
        title = (j.get("title") or "").strip()
        company = (j.get("company_name") or "Unknown").strip()
        company_logo = ""
        location_raw = j.get("location") or "Germany"
        remote_flag = bool(j.get("remote"))
        emp_raw = ", ".join(j.get("job_types") or []) if isinstance(j.get("job_types"), list) else ""
        level_raw = emp_raw
        tags_list = j.get("tags") or []
        desc_clean = clean_html(j.get("description") or "")
        sal_min, sal_max, sal_cur, sal_per = None, None, None, None
        job_url = j.get("url") or ""
        pub_date = parse_timestamp_to_date(j.get("created_at"))

    elif source_name == "himalayas":
        title = (j.get("title") or "").strip()
        company = (j.get("companyName") or "Unknown").strip()
        company_logo = j.get("companyLogo") or ""
        locs = j.get("locationRestrictions") or []
        location_raw = ", ".join(locs) if locs else "Worldwide"
        remote_flag = True
        emp_raw = j.get("employmentType") or "Full Time"
        sens = j.get("seniority") or []
        level_raw = ", ".join(sens) if isinstance(sens, list) else str(sens)
        tags_list = (j.get("categories") or []) + (j.get("parentCategories") or [])
        desc_clean = clean_html(j.get("description") or j.get("excerpt") or "")
        sal_min = j.get("minSalary")
        sal_max = j.get("maxSalary")
        sal_cur = j.get("currency")
        sal_per = j.get("salaryPeriod")
        job_url = j.get("applicationLink") or j.get("guid") or ""
        pub_date = parse_timestamp_to_date(j.get("pubDate"))
    else:
        return None

    # Skip completely empty records without a title
    if not title:
        return None

    tags_text = " ".join(str(t) for t in tags_list)
    work_mode = derive_work_mode(source_name, remote_flag, title, desc_clean, location_raw)
    seniority = derive_seniority(title, level_raw)
    is_data_role, role_category = classify_role(title, tags_text)
    emp_type = normalise_employment_type(emp_raw)
    country = normalise_country(source_name, location_raw)
    sal_min_eur, sal_max_eur, sal_mid_eur = normalise_salary_to_eur_yr(sal_min, sal_max, sal_cur, sal_per)
    skill_pairs = extract_skills(title, tags_text, desc_clean)
    skill_names = [s[0] for s in skill_pairs]

    return {
        "job_id": make_job_id(source_name, source_job_id, title, company),
        "source_name": source_name,
        "source_job_id": source_job_id,
        "title": title,
        "company_name": company,
        "company_logo": company_logo,
        "location_raw": location_raw,
        "country": country,
        "work_mode": work_mode,
        "employment_type": emp_type,
        "seniority": seniority,
        "is_data_role": is_data_role,
        "role_category": role_category,
        "salary_min_orig": float(sal_min) if (sal_min not in (None, "", 0)) else None,
        "salary_max_orig": float(sal_max) if (sal_max not in (None, "", 0)) else None,
        "salary_currency_orig": str(sal_cur).upper() if sal_cur else None,
        "salary_period_orig": str(sal_per).lower() if sal_per else None,
        "salary_min_eur_yr": sal_min_eur,
        "salary_max_eur_yr": sal_max_eur,
        "salary_mid_eur_yr": sal_mid_eur,
        "skills": skill_names,
        "skill_pairs": skill_pairs,
        "skill_count": len(skill_names),
        # I keep up to 4,000 chars of clean text for display and search in the SwipeHire app
        "description_clean": desc_clean[:4000],
        "job_url": job_url,
        "published_at": pub_date,
        "ingested_at": ingested_at,
        "source_file": source_file,
    }

# COMMAND ----------

# ==============================================================================
# 4. Read All 4 Bronze Tables, Transform, and Deduplicate
# ==============================================================================

BRONZE_TABLES = [
    "workspace.jm_bronze.jobicy_jobs_raw",
    "workspace.jm_bronze.remoteok_jobs_raw",
    "workspace.jm_bronze.arbeitnow_jobs_raw",
    "workspace.jm_bronze.himalayas_jobs_raw",
]

# I collect all Bronze rows (503 rows easily fit in driver memory on Serverless compute)
parsed_records = []
for tbl in BRONZE_TABLES:
    bronze_rows = spark.table(tbl).collect()
    count_before = len(parsed_records)
    for r in bronze_rows:
        rec = parse_bronze_row(r["source_name"], r["source_job_id"], r["source_file"], r["ingested_at"], r["raw_payload"])
        if rec:
            parsed_records.append(rec)
    print(f"Parsed {len(parsed_records) - count_before} rows from {tbl}")

print(f"\nTotal parsed rows before deduplication: {len(parsed_records)}")

# --- Deduplication ---
# Step A: deduplicate by exact job_id (handles re-ingested snapshots from the same source)
# Step B: deduplicate cross-source duplicates by normalized (company_name, title)
# When two duplicates exist, I keep the richer record (has salary + more extracted skills)
dedup_map = {}
for rec in parsed_records:
    dedup_key = (
        re.sub(r"\s+", " ", rec["company_name"].lower().strip()),
        re.sub(r"\s+", " ", rec["title"].lower().strip()),
    )
    richness_score = (1 if rec["salary_mid_eur_yr"] is not None else 0, rec["skill_count"], len(rec["description_clean"]))

    if dedup_key not in dedup_map:
        dedup_map[dedup_key] = (richness_score, rec)
    else:
        existing_score, _ = dedup_map[dedup_key]
        if richness_score > existing_score:
            dedup_map[dedup_key] = (richness_score, rec)

clean_jobs = [item[1] for item in dedup_map.values()]
duplicates_removed = len(parsed_records) - len(clean_jobs)
print(f"Duplicates removed: {duplicates_removed}")
print(f"Unique clean jobs ready for Silver: {len(clean_jobs)}")

# COMMAND ----------

# ==============================================================================
# 5. Write Silver Delta Tables: jobs_clean & job_skills
# ==============================================================================

JOBS_CLEAN_SCHEMA = StructType([
    StructField("job_id", StringType(), False),
    StructField("source_name", StringType(), False),
    StructField("source_job_id", StringType(), True),
    StructField("title", StringType(), False),
    StructField("company_name", StringType(), False),
    StructField("company_logo", StringType(), True),
    StructField("location_raw", StringType(), True),
    StructField("country", StringType(), True),
    StructField("work_mode", StringType(), False),
    StructField("employment_type", StringType(), True),
    StructField("seniority", StringType(), True),
    StructField("is_data_role", BooleanType(), False),
    StructField("role_category", StringType(), False),
    StructField("salary_min_orig", DoubleType(), True),
    StructField("salary_max_orig", DoubleType(), True),
    StructField("salary_currency_orig", StringType(), True),
    StructField("salary_period_orig", StringType(), True),
    StructField("salary_min_eur_yr", DoubleType(), True),
    StructField("salary_max_eur_yr", DoubleType(), True),
    StructField("salary_mid_eur_yr", DoubleType(), True),
    StructField("skills", ArrayType(StringType()), False),
    StructField("skill_count", IntegerType(), False),
    StructField("description_clean", StringType(), True),
    StructField("job_url", StringType(), True),
    StructField("published_at", StringType(), True),
    StructField("ingested_at", StringType(), False),
    StructField("source_file", StringType(), False),
])

JOB_SKILLS_SCHEMA = StructType([
    StructField("job_id", StringType(), False),
    StructField("source_name", StringType(), False),
    StructField("is_data_role", BooleanType(), False),
    StructField("work_mode", StringType(), False),
    StructField("skill_name", StringType(), False),
    StructField("skill_category", StringType(), False),
])

# I prepare the row tuples for jobs_clean and exploded job_skills
jobs_rows = [
    tuple(rec[f.name] for f in JOBS_CLEAN_SCHEMA.fields)
    for rec in clean_jobs
]

skills_rows = []
for rec in clean_jobs:
    for skill_name, skill_cat in rec["skill_pairs"]:
        skills_rows.append((
            rec["job_id"],
            rec["source_name"],
            rec["is_data_role"],
            rec["work_mode"],
            skill_name,
            skill_cat,
        ))

df_jobs_clean = spark.createDataFrame(jobs_rows, schema=JOBS_CLEAN_SCHEMA)
df_job_skills = spark.createDataFrame(skills_rows, schema=JOB_SKILLS_SCHEMA)

# I save both Silver tables as managed Delta tables inside workspace.jm_silver
(
    df_jobs_clean.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("workspace.jm_silver.jobs_clean")
)

(
    df_job_skills.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("workspace.jm_silver.job_skills")
)

print(f"✅ Saved {df_jobs_clean.count()} rows to workspace.jm_silver.jobs_clean")
print(f"✅ Saved {df_job_skills.count()} rows to workspace.jm_silver.job_skills")

# COMMAND ----------

# I check the breakdown by source, work_mode, and role_category to verify my cleaning rules
display(spark.sql("""
    SELECT
        source_name,
        work_mode,
        COUNT(*) AS total_jobs,
        SUM(CASE WHEN is_data_role THEN 1 ELSE 0 END) AS data_roles,
        COUNT(salary_mid_eur_yr) AS jobs_with_salary,
        ROUND(AVG(salary_mid_eur_yr), 0) AS avg_salary_eur_yr
    FROM workspace.jm_silver.jobs_clean
    GROUP BY source_name, work_mode
    ORDER BY source_name, total_jobs DESC
"""))

# COMMAND ----------

# I check the top 15 most in-demand skills across Data Roles to verify skill extraction
display(spark.sql("""
    SELECT
        skill_name,
        skill_category,
        COUNT(DISTINCT job_id) AS data_job_mentions
    FROM workspace.jm_silver.job_skills
    WHERE is_data_role = true
    GROUP BY skill_name, skill_category
    ORDER BY data_job_mentions DESC
    LIMIT 15
"""))
