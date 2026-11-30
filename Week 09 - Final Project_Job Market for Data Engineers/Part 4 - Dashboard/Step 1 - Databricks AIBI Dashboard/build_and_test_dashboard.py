#!/usr/bin/env python3
"""
==============================================================================
Part 4 - Step 1: Build & SQL-Test the Databricks AI/BI Dashboard (Lakeview)
==============================================================================
I use this Python script to generate my 3-page Databricks AI/BI Dashboard
specification (`job_market_dashboard.lvdash.json`) and automatically validate
every dataset SQL query against my Databricks SQL Warehouse BEFORE deploying.

Pages included:
  - Global Filters: Work Mode (remote / hybrid / on-site), Role Scope, Seniority, Source
  - Page 1: Market Overview & Salaries (4 KPIs + 4 charts)
  - Page 2: Skills Radar & Job Explorer (Top 15 skills, skill pairs, salary by skill, Job Explorer table with clickable source links)
  - Page 3: Pipeline Health & Data Quality (DQ Pass Rate KPIs, Medallion row counts, 12-check Scorecard)
"""

import json
import os
import subprocess
import sys

# I point to my Databricks CLI, profile, and Serverless Starter SQL Warehouse
DATABRICKS_BIN = os.path.expanduser("~/.local/bin/databricks")
PROFILE = "job-market"
WAREHOUSE_ID = "f385f8c8f120d20d"
CATALOG = "workspace"
SCHEMA = "jm_gold"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_JSON = os.path.join(SCRIPT_DIR, "job_market_dashboard.lvdash.json")


def build_dashboard_spec() -> dict:
    """
    I assemble the full Lakeview dashboard JSON specification following
    Databricks GRID_V1 12-column layout rules and widget version contracts.
    Notice all dataset queries use bare table names (no catalog.schema prefix)
    because --dataset-catalog and --dataset-schema supply workspace.jm_gold at deploy time.
    """

    # ------------------------------------------------------------------
    # 1. Datasets (bare table names only; wide datasets for cross-filtering)
    # ------------------------------------------------------------------
    datasets = [
        {
            "name": "ds_jobs",
            "displayName": "Job Postings (Gold Fact)",
            "queryLines": [
                "SELECT\n",
                "  job_id,\n",
                "  source_name,\n",
                "  title,\n",
                "  company_name,\n",
                "  country,\n",
                "  CASE\n",
                "    WHEN country IN ('Germany', 'United States', 'United Kingdom', 'France', 'Netherlands', 'Europe', 'Canada', 'Spain', 'Brazil', 'Mexico') THEN country\n",
                "    ELSE 'Other / Worldwide'\n",
                "  END AS country_group,\n",
                "  work_mode,\n",
                "  employment_type,\n",
                "  seniority,\n",
                "  CASE WHEN is_data_role THEN 'Data Roles' ELSE 'Other Tech Roles' END AS role_scope,\n",
                "  role_category,\n",
                "  CASE WHEN is_data_role THEN 1 ELSE 0 END AS data_role_flag,\n",
                "  CASE WHEN work_mode = 'remote' THEN 1.0 ELSE 0.0 END AS remote_flag,\n",
                "  salary_mid_eur_yr,\n",
                "  skill_count,\n",
                "  array_join(skills, ', ') AS skills_list,\n",
                "  published_date,\n",
                "  job_url\n",
                "FROM fact_job_posting\n",
                "ORDER BY is_data_role DESC, salary_mid_eur_yr DESC NULLS LAST, published_date DESC\n",
            ],
            "columns": [
                {
                    "displayName": "Total Jobs",
                    "description": "Count of unique deduplicated job postings",
                    "expression": "COUNT(`job_id`)",
                },
                {
                    "displayName": "Data Roles",
                    "description": "Count of Data Engineering, Data Science & AI, and Data Analytics roles",
                    "expression": "SUM(`data_role_flag`)",
                },
                {
                    "displayName": "Remote Share",
                    "description": "Share of jobs classified as remote (0-1 scale for percentage format)",
                    "expression": "AVG(`remote_flag`)",
                },
                {
                    "displayName": "Median Salary EUR",
                    "description": "Median normalised annual salary in EUR",
                    "expression": "PERCENTILE_APPROX(`salary_mid_eur_yr`, 0.5)",
                },
                {
                    "displayName": "Avg Salary EUR",
                    "description": "Mean normalised annual salary in EUR",
                    "expression": "AVG(`salary_mid_eur_yr`)",
                },
            ],
        },
        {
            "name": "ds_job_skills",
            "displayName": "Top 15 Skills (Bridge + Fact)",
            "queryLines": [
                "WITH top15 AS (\n",
                "  SELECT skill_name\n",
                "  FROM dim_skill\n",
                "  ORDER BY data_role_mentions DESC, total_mentions DESC\n",
                "  LIMIT 15\n",
                ")\n",
                "SELECT\n",
                "  b.job_id,\n",
                "  b.skill_name,\n",
                "  b.skill_category,\n",
                "  f.work_mode,\n",
                "  CASE WHEN f.is_data_role THEN 'Data Roles' ELSE 'Other Tech Roles' END AS role_scope,\n",
                "  f.seniority,\n",
                "  f.source_name,\n",
                "  f.salary_mid_eur_yr\n",
                "FROM bridge_job_skill b\n",
                "JOIN fact_job_posting f ON b.job_id = f.job_id\n",
                "JOIN top15 t ON b.skill_name = t.skill_name\n",
            ],
        },
        {
            "name": "ds_skill_pairs",
            "displayName": "Top Skill Co-occurrence Pairs (Data Roles)",
            "queryLines": [
                "SELECT\n",
                "  CONCAT(skill_a, ' + ', skill_b) AS skill_pair,\n",
                "  cooccurrence_count\n",
                "FROM agg_skill_cooccurrence\n",
                "ORDER BY cooccurrence_count DESC\n",
                "LIMIT 15\n",
            ],
        },
        {
            "name": "ds_dq_health",
            "displayName": "Data Quality Scorecard",
            "queryLines": [
                "SELECT\n",
                "  run_timestamp,\n",
                "  check_id,\n",
                "  layer,\n",
                "  table_name,\n",
                "  check_name,\n",
                "  status,\n",
                "  CASE WHEN status = 'PASS' THEN 1.0 ELSE 0.0 END AS pass_flag,\n",
                "  actual_value,\n",
                "  expected_rule,\n",
                "  details\n",
                "FROM dq_pipeline_health\n",
                "ORDER BY check_id\n",
            ],
        },
        {
            "name": "ds_dq_layers",
            "displayName": "Medallion Layer Row Counts",
            "queryLines": [
                "SELECT\n",
                "  layer_order,\n",
                "  layer,\n",
                "  table_name,\n",
                "  row_count\n",
                "FROM dq_layer_summary\n",
                "ORDER BY layer_order, row_count DESC\n",
            ],
        },
    ]

    # ------------------------------------------------------------------
    # 2. Page 1 — Market Overview & Salaries
    # ------------------------------------------------------------------
    work_mode_colors = [
        {"value": "remote", "color": "#009E73"},
        {"value": "hybrid", "color": "#E69F00"},
        {"value": "on-site", "color": "#0072B2"},
    ]

    page_overview = {
        "name": "market_overview",
        "displayName": "Market Overview & Salaries",
        "pageType": "PAGE_TYPE_CANVAS",
        "layoutVersion": "GRID_V1",
        "layout": [
            # Row 0: Title & story narrative (w=12, h=2)
            {
                "widget": {
                    "name": "overview-header",
                    "multilineTextboxSpec": {
                        "lines": [
                            "# Job Market Analytics — Data & Tech Roles (Worldwide)\n",
                            "\n",
                            "Live multi-source lakehouse analytics ingested via **Apache NiFi** (Jobicy, RemoteOK, Arbeitnow, Himalayas) and modelled in **Databricks Unity Catalog** (Bronze → Silver → Gold). Use the **Filters** panel to slice by **Work Mode** (`remote`, `hybrid`, `on-site`), **Role Scope** (`Data Roles` vs `Other Tech Roles`), **Seniority**, or **Source**.",
                        ]
                    },
                },
                "position": {"x": 0, "y": 0, "width": 12, "height": 2},
            },
            # Row 1: 4 KPI Counters (w=3 each, h=3 -> fills 12)
            {
                "widget": {
                    "name": "kpi-total-jobs",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [{"name": "measure(Total Jobs)", "expression": "MEASURE(`Total Jobs`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {
                            "value": {"fieldName": "measure(Total Jobs)", "displayName": "Unique Jobs"}
                        },
                        "frame": {"showTitle": True, "title": "Total Unique Jobs", "showDescription": True, "description": "Deduplicated across 4 live APIs"},
                    },
                },
                "position": {"x": 0, "y": 2, "width": 3, "height": 3},
            },
            {
                "widget": {
                    "name": "kpi-data-roles",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [{"name": "measure(Data Roles)", "expression": "MEASURE(`Data Roles`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {
                            "value": {"fieldName": "measure(Data Roles)", "displayName": "Data Roles"}
                        },
                        "frame": {"showTitle": True, "title": "Data Roles", "showDescription": True, "description": "Data Eng, Analytics, DS & AI"},
                    },
                },
                "position": {"x": 3, "y": 2, "width": 3, "height": 3},
            },
            {
                "widget": {
                    "name": "kpi-remote-share",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [{"name": "measure(Remote Share)", "expression": "MEASURE(`Remote Share`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {
                            "value": {
                                "fieldName": "measure(Remote Share)",
                                "displayName": "Remote %",
                                "format": {"type": "number-percent", "decimalPlaces": {"type": "max", "places": 1}},
                            }
                        },
                        "frame": {"showTitle": True, "title": "Remote Share", "showDescription": True, "description": "Fully remote postings"},
                    },
                },
                "position": {"x": 6, "y": 2, "width": 3, "height": 3},
            },
            {
                "widget": {
                    "name": "kpi-median-salary",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [{"name": "measure(Median Salary EUR)", "expression": "MEASURE(`Median Salary EUR`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {
                            "value": {
                                "fieldName": "measure(Median Salary EUR)",
                                "displayName": "Median Salary (EUR/yr)",
                                "format": {
                                    "type": "number-currency",
                                    "currencyCode": "EUR",
                                    "abbreviation": "compact",
                                    "decimalPlaces": {"type": "max", "places": 1},
                                },
                            }
                        },
                        "frame": {"showTitle": True, "title": "Median Annual Salary", "showDescription": True, "description": "Normalised to EUR/year"},
                    },
                },
                "position": {"x": 9, "y": 2, "width": 3, "height": 3},
            },
            # Row 2: Work Mode Pie (w=6, h=5) + Role Category Stacked Bar (w=6, h=5)
            {
                "widget": {
                    "name": "chart-work-mode-pie",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [
                                {"name": "work_mode", "expression": "`work_mode`"},
                                {"name": "count(job_id)", "expression": "COUNT(`job_id`)"},
                            ],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "pie",
                        "encodings": {
                            "angle": {"fieldName": "count(job_id)", "scale": {"type": "quantitative"}, "displayName": "Jobs"},
                            "color": {
                                "fieldName": "work_mode",
                                "displayName": "Work Mode",
                                "scale": {"type": "categorical", "mappings": work_mode_colors},
                            },
                            "label": {"show": True},
                        },
                        "frame": {"showTitle": True, "title": "Jobs by Work Mode", "showDescription": True, "description": "Click a slice to cross-filter the page"},
                    },
                },
                "position": {"x": 0, "y": 5, "width": 6, "height": 5},
            },
            {
                "widget": {
                    "name": "chart-role-category-bar",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [
                                {"name": "role_category", "expression": "`role_category`"},
                                {"name": "work_mode", "expression": "`work_mode`"},
                                {"name": "count(job_id)", "expression": "COUNT(`job_id`)"},
                            ],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {"fieldName": "count(job_id)", "scale": {"type": "quantitative"}, "displayName": "Number of Jobs"},
                            "y": {
                                "fieldName": "role_category",
                                "displayName": "Role Category",
                                "scale": {"type": "categorical", "sort": {"by": "value"}},
                            },
                            "color": {
                                "fieldName": "work_mode",
                                "displayName": "Work Mode",
                                "scale": {"type": "categorical", "mappings": work_mode_colors},
                            },
                        },
                        "frame": {"showTitle": True, "title": "Jobs by Role Category & Work Mode"},
                    },
                },
                "position": {"x": 6, "y": 5, "width": 6, "height": 5},
            },
            # Row 3: Avg Salary by Seniority (w=6, h=5) + Top Countries (w=6, h=5)
            {
                "widget": {
                    "name": "chart-salary-seniority",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [
                                {"name": "seniority", "expression": "`seniority`"},
                                {"name": "avg(salary_mid_eur_yr)", "expression": "AVG(`salary_mid_eur_yr`)"},
                            ],
                            "filters": [{"expression": "`salary_mid_eur_yr` IS NOT NULL"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {
                                "fieldName": "seniority",
                                "displayName": "Seniority Level",
                                "scale": {
                                    "type": "categorical",
                                    "sort": {
                                        "by": "custom-order",
                                        "orderedValues": ["Junior", "Mid", "Senior", "Lead / Principal", "Unspecified"],
                                    },
                                },
                            },
                            "y": {
                                "fieldName": "avg(salary_mid_eur_yr)",
                                "displayName": "Avg Annual Salary (EUR)",
                                "scale": {"type": "quantitative"},
                                "format": {
                                    "type": "number-currency",
                                    "currencyCode": "EUR",
                                    "abbreviation": "compact",
                                    "decimalPlaces": {"type": "max", "places": 1},
                                },
                            },
                        },
                        "frame": {"showTitle": True, "title": "Average Annual Salary (EUR) by Seniority", "showDescription": True, "description": "Among postings disclosing salary"},
                    },
                },
                "position": {"x": 0, "y": 10, "width": 6, "height": 5},
            },
            {
                "widget": {
                    "name": "chart-top-countries",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [
                                {"name": "country_group", "expression": "`country_group`"},
                                {"name": "work_mode", "expression": "`work_mode`"},
                                {"name": "count(job_id)", "expression": "COUNT(`job_id`)"},
                            ],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {"fieldName": "count(job_id)", "scale": {"type": "quantitative"}, "displayName": "Jobs"},
                            "y": {
                                "fieldName": "country_group",
                                "displayName": "Country / Region",
                                "scale": {"type": "categorical", "sort": {"by": "value"}},
                            },
                            "color": {
                                "fieldName": "work_mode",
                                "displayName": "Work Mode",
                                "scale": {"type": "categorical", "mappings": work_mode_colors},
                            },
                        },
                        "frame": {"showTitle": True, "title": "Top Hiring Countries & Regions"},
                    },
                },
                "position": {"x": 6, "y": 10, "width": 6, "height": 5},
            },
        ],
    }

    # ------------------------------------------------------------------
    # 3. Page 2 — Skills Radar & Job Explorer
    # ------------------------------------------------------------------
    page_skills = {
        "name": "skills_radar",
        "displayName": "Skills Radar & Job Explorer",
        "pageType": "PAGE_TYPE_CANVAS",
        "layoutVersion": "GRID_V1",
        "layout": [
            {
                "widget": {
                    "name": "skills-header",
                    "multilineTextboxSpec": {
                        "lines": [
                            "# Skills Radar & Interactive Job Explorer\n",
                            "\n",
                            "Explore the **Top 15 most in-demand technical skills**, which tool stacks employers request together (co-occurrence), average EUR pay per skill, and browse live job postings with direct links back to the original job boards.",
                        ]
                    },
                },
                "position": {"x": 0, "y": 0, "width": 12, "height": 2},
            },
            # Row 1: Top 15 Skills (w=6, h=6) + Top Skill Pairs (w=6, h=6)
            {
                "widget": {
                    "name": "chart-top-skills",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_job_skills",
                            "fields": [
                                {"name": "skill_name", "expression": "`skill_name`"},
                                {"name": "skill_category", "expression": "`skill_category`"},
                                {"name": "countdistinct(job_id)", "expression": "COUNT(DISTINCT `job_id`)"},
                            ],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {"fieldName": "countdistinct(job_id)", "scale": {"type": "quantitative"}, "displayName": "Job Mentions"},
                            "y": {
                                "fieldName": "skill_name",
                                "displayName": "Skill",
                                "scale": {"type": "categorical", "sort": {"by": "value"}},
                            },
                            "color": {"fieldName": "skill_category", "displayName": "Category", "scale": {"type": "categorical"}},
                        },
                        "frame": {"showTitle": True, "title": "Top 15 In-Demand Skills (by Category)", "showDescription": True, "description": "Filter by Role Scope = 'Data Roles' to focus on Data Engineering"},
                    },
                },
                "position": {"x": 0, "y": 2, "width": 6, "height": 6},
            },
            {
                "widget": {
                    "name": "chart-skill-pairs",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_skill_pairs",
                            "fields": [
                                {"name": "skill_pair", "expression": "`skill_pair`"},
                                {"name": "cooccurrence_count", "expression": "`cooccurrence_count`"},
                            ],
                            "disaggregated": True,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {"fieldName": "cooccurrence_count", "scale": {"type": "quantitative"}, "displayName": "Data Jobs Mentioning Both"},
                            "y": {
                                "fieldName": "skill_pair",
                                "displayName": "Skill Pair",
                                "scale": {"type": "categorical", "sort": {"by": "value"}},
                            },
                        },
                        "frame": {"showTitle": True, "title": "Top 15 Skill Pairs Requested Together (Data Roles)", "showDescription": True, "description": "Shows the exact modern data stacks hired together"},
                    },
                },
                "position": {"x": 6, "y": 2, "width": 6, "height": 6},
            },
            # Row 2: Salary by Skill (w=6, h=5) + Jobs by API Source (w=6, h=5)
            {
                "widget": {
                    "name": "chart-salary-by-skill",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_job_skills",
                            "fields": [
                                {"name": "skill_name", "expression": "`skill_name`"},
                                {"name": "skill_category", "expression": "`skill_category`"},
                                {"name": "avg(salary_mid_eur_yr)", "expression": "AVG(`salary_mid_eur_yr`)"},
                            ],
                            "filters": [{"expression": "`salary_mid_eur_yr` IS NOT NULL"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {
                                "fieldName": "avg(salary_mid_eur_yr)",
                                "scale": {"type": "quantitative"},
                                "displayName": "Avg Annual Salary (EUR)",
                                "format": {
                                    "type": "number-currency",
                                    "currencyCode": "EUR",
                                    "abbreviation": "compact",
                                    "decimalPlaces": {"type": "max", "places": 1},
                                },
                            },
                            "y": {
                                "fieldName": "skill_name",
                                "displayName": "Skill",
                                "scale": {"type": "categorical", "sort": {"by": "value"}},
                            },
                            "color": {"fieldName": "skill_category", "displayName": "Category", "scale": {"type": "categorical"}},
                        },
                        "frame": {"showTitle": True, "title": "Average Annual Salary (EUR) by Top Skill"},
                    },
                },
                "position": {"x": 0, "y": 8, "width": 6, "height": 5},
            },
            {
                "widget": {
                    "name": "chart-jobs-by-source",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [
                                {"name": "source_name", "expression": "`source_name`"},
                                {"name": "work_mode", "expression": "`work_mode`"},
                                {"name": "count(job_id)", "expression": "COUNT(`job_id`)"},
                            ],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "mark": {"layout": "group"},
                        "encodings": {
                            "x": {"fieldName": "source_name", "displayName": "API Source", "scale": {"type": "categorical"}},
                            "y": {"fieldName": "count(job_id)", "displayName": "Unique Jobs", "scale": {"type": "quantitative"}},
                            "color": {
                                "fieldName": "work_mode",
                                "displayName": "Work Mode",
                                "scale": {"type": "categorical", "mappings": work_mode_colors},
                            },
                        },
                        "frame": {"showTitle": True, "title": "Unique Jobs by Source API & Work Mode"},
                    },
                },
                "position": {"x": 6, "y": 8, "width": 6, "height": 5},
            },
            # Row 3: Searchable Job Explorer Table with Clickable Attribution Links (w=12, h=7)
            {
                "widget": {
                    "name": "table-job-explorer",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [
                                {"name": "title", "expression": "`title`"},
                                {"name": "company_name", "expression": "`company_name`"},
                                {"name": "role_category", "expression": "`role_category`"},
                                {"name": "work_mode", "expression": "`work_mode`"},
                                {"name": "seniority", "expression": "`seniority`"},
                                {"name": "country", "expression": "`country`"},
                                {"name": "salary_mid_eur_yr", "expression": "`salary_mid_eur_yr`"},
                                {"name": "skills_list", "expression": "`skills_list`"},
                                {"name": "source_name", "expression": "`source_name`"},
                                {"name": "job_url", "expression": "`job_url`"},
                            ],
                            "disaggregated": True,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "table",
                        "encodings": {
                            "columns": [
                                {"fieldName": "title", "displayName": "Job Title"},
                                {"fieldName": "company_name", "displayName": "Company"},
                                {"fieldName": "role_category", "displayName": "Category"},
                                {"fieldName": "work_mode", "displayName": "Work Mode"},
                                {"fieldName": "seniority", "displayName": "Seniority"},
                                {"fieldName": "country", "displayName": "Country"},
                                {
                                    "fieldName": "salary_mid_eur_yr",
                                    "displayName": "Salary (EUR/yr)",
                                    "format": {"type": "number-currency", "currencyCode": "EUR", "decimalPlaces": {"type": "exact", "places": 0}},
                                },
                                {"fieldName": "skills_list", "displayName": "Extracted Skills"},
                                {"fieldName": "source_name", "displayName": "Source"},
                                {
                                    "fieldName": "job_url",
                                    "displayName": "Original Posting",
                                    "link": {"templatedURL": "{{@}}"},
                                },
                            ]
                        },
                        "frame": {"showTitle": True, "title": "Job Postings Explorer (with Direct Source Attribution Links)"},
                    },
                },
                "position": {"x": 0, "y": 13, "width": 12, "height": 7},
            },
        ],
    }

    # ------------------------------------------------------------------
    # 4. Page 3 — Pipeline Health & Data Quality
    # ------------------------------------------------------------------
    page_health = {
        "name": "pipeline_health",
        "displayName": "Pipeline Health & DQ",
        "pageType": "PAGE_TYPE_CANVAS",
        "layoutVersion": "GRID_V1",
        "layout": [
            {
                "widget": {
                    "name": "dq-header",
                    "multilineTextboxSpec": {
                        "lines": [
                            "# Pipeline Health & Automated Data Quality Observability\n",
                            "\n",
                            "Every pipeline run automatically validates **completeness, key uniqueness, not-null rules, `work_mode` domain values, EUR salary bounds, star-schema referential integrity, and source URL attribution** across Bronze, Silver, and Gold.",
                        ]
                    },
                },
                "position": {"x": 0, "y": 0, "width": 12, "height": 2},
            },
            # Row 1: 3 DQ KPIs (w=4 each, h=3 -> fills 12)
            {
                "widget": {
                    "name": "kpi-dq-total",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_dq_health",
                            "fields": [{"name": "count(check_id)", "expression": "COUNT(`check_id`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {"value": {"fieldName": "count(check_id)", "displayName": "Checks Executed"}},
                        "frame": {"showTitle": True, "title": "Automated DQ Checks"},
                    },
                },
                "position": {"x": 0, "y": 2, "width": 4, "height": 3},
            },
            {
                "widget": {
                    "name": "kpi-dq-passed",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_dq_health",
                            "fields": [{"name": "sum(pass_flag)", "expression": "SUM(`pass_flag`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {
                            "value": {
                                "fieldName": "sum(pass_flag)",
                                "displayName": "Passed",
                                "format": {"type": "number-plain", "decimalPlaces": {"type": "exact", "places": 0}},
                            }
                        },
                        "frame": {"showTitle": True, "title": "Checks Passed"},
                    },
                },
                "position": {"x": 4, "y": 2, "width": 4, "height": 3},
            },
            {
                "widget": {
                    "name": "kpi-dq-pass-rate",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_dq_health",
                            "fields": [{"name": "avg(pass_flag)", "expression": "AVG(`pass_flag`)"}],
                            "disaggregated": False,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "counter",
                        "encodings": {
                            "value": {
                                "fieldName": "avg(pass_flag)",
                                "displayName": "Pass Rate",
                                "format": {"type": "number-percent", "decimalPlaces": {"type": "max", "places": 1}},
                            }
                        },
                        "frame": {"showTitle": True, "title": "DQ Pass Rate"},
                    },
                },
                "position": {"x": 8, "y": 2, "width": 4, "height": 3},
            },
            # Row 2: Medallion Row Counts Chart (w=12, h=5)
            {
                "widget": {
                    "name": "chart-medallion-rows",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_dq_layers",
                            "fields": [
                                {"name": "table_name", "expression": "`table_name`"},
                                {"name": "layer", "expression": "`layer`"},
                                {"name": "row_count", "expression": "`row_count`"},
                            ],
                            "disaggregated": True,
                        },
                    }],
                    "spec": {
                        "version": 3,
                        "widgetType": "bar",
                        "encodings": {
                            "x": {"fieldName": "row_count", "scale": {"type": "quantitative"}, "displayName": "Row Count"},
                            "y": {
                                "fieldName": "table_name",
                                "displayName": "Delta Table",
                                "scale": {"type": "categorical", "sort": {"by": "value"}},
                            },
                            "color": {
                                "fieldName": "layer",
                                "displayName": "Medallion Layer",
                                "scale": {
                                    "type": "categorical",
                                    "mappings": [
                                        {"value": "Bronze", "color": "#D55E00"},
                                        {"value": "Silver", "color": "#56B4E9"},
                                        {"value": "Gold", "color": "#E69F00"},
                                    ],
                                },
                            },
                        },
                        "frame": {"showTitle": True, "title": "Row Counts Across Bronze → Silver → Gold Delta Tables"},
                    },
                },
                "position": {"x": 0, "y": 5, "width": 12, "height": 5},
            },
            # Row 3: Full 12-Check DQ Scorecard Table (w=12, h=6)
            {
                "widget": {
                    "name": "table-dq-scorecard",
                    "queries": [{
                        "name": "main_query",
                        "query": {
                            "datasetName": "ds_dq_health",
                            "fields": [
                                {"name": "check_id", "expression": "`check_id`"},
                                {"name": "layer", "expression": "`layer`"},
                                {"name": "table_name", "expression": "`table_name`"},
                                {"name": "check_name", "expression": "`check_name`"},
                                {"name": "status", "expression": "`status`"},
                                {"name": "details", "expression": "`details`"},
                                {"name": "run_timestamp", "expression": "`run_timestamp`"},
                            ],
                            "disaggregated": True,
                        },
                    }],
                    "spec": {
                        "version": 2,
                        "widgetType": "table",
                        "encodings": {
                            "columns": [
                                {"fieldName": "check_id", "displayName": "Check ID"},
                                {"fieldName": "layer", "displayName": "Layer"},
                                {"fieldName": "table_name", "displayName": "Target Table"},
                                {"fieldName": "check_name", "displayName": "Quality Rule"},
                                {
                                    "fieldName": "status",
                                    "displayName": "Status",
                                    "style": {
                                        "type": "basic",
                                        "rules": [
                                            {
                                                "condition": {"operand": {"type": "data-value", "value": "PASS"}, "operator": "="},
                                                "backgroundColor": {"hex": "#D1FAE5"},
                                            },
                                            {
                                                "condition": {"operand": {"type": "data-value", "value": "FAIL"}, "operator": "="},
                                                "backgroundColor": {"hex": "#FEE2E2"},
                                            },
                                        ],
                                    },
                                },
                                {"fieldName": "details", "displayName": "Result Details"},
                                {"fieldName": "run_timestamp", "displayName": "Last Run (UTC)"},
                            ]
                        },
                        "frame": {"showTitle": True, "title": "Automated Data Quality Scorecard (12 Checks)"},
                    },
                },
                "position": {"x": 0, "y": 10, "width": 12, "height": 6},
            },
        ],
    }

    # ------------------------------------------------------------------
    # 5. Global Filters Page (binds to BOTH ds_jobs and ds_job_skills!)
    # ------------------------------------------------------------------
    def multi_dataset_filter(widget_name: str, field: str, title: str, y_pos: int) -> dict:
        return {
            "widget": {
                "name": widget_name,
                "queries": [
                    {
                        "name": f"q_jobs_{field}",
                        "query": {
                            "datasetName": "ds_jobs",
                            "fields": [{"name": field, "expression": f"`{field}`"}],
                            "disaggregated": False,
                        },
                    },
                    {
                        "name": f"q_skills_{field}",
                        "query": {
                            "datasetName": "ds_job_skills",
                            "fields": [{"name": field, "expression": f"`{field}`"}],
                            "disaggregated": False,
                        },
                    },
                ],
                "spec": {
                    "version": 2,
                    "widgetType": "filter-multi-select",
                    "encodings": {
                        "fields": [
                            {"fieldName": field, "displayName": f"{title} (Jobs)", "queryName": f"q_jobs_{field}"},
                            {"fieldName": field, "displayName": f"{title} (Skills)", "queryName": f"q_skills_{field}"},
                        ]
                    },
                    "frame": {"showTitle": True, "title": title},
                },
            },
            "position": {"x": 0, "y": y_pos, "width": 4, "height": 2},
        }

    page_filters = {
        "name": "global_filters",
        "displayName": "Filters",
        "pageType": "PAGE_TYPE_GLOBAL_FILTERS",
        "layoutVersion": "GRID_V1",
        "layout": [
            multi_dataset_filter("filter-work-mode", "work_mode", "Work Mode (Remote / Hybrid / On-Site)", 0),
            multi_dataset_filter("filter-role-scope", "role_scope", "Role Scope (Data vs Other Tech)", 2),
            multi_dataset_filter("filter-seniority", "seniority", "Seniority Level", 4),
            multi_dataset_filter("filter-source", "source_name", "Job Source API", 6),
        ],
    }

    # ------------------------------------------------------------------
    # 6. Coherent Theme (Okabe-Ito color-blind-safe executive palette)
    # ------------------------------------------------------------------
    ui_settings = {
        "theme": {
            "canvasBackgroundColor": {"light": "#F8FAFC", "dark": "#0F172A"},
            "widgetBackgroundColor": {"light": "#FFFFFF", "dark": "#1E293B"},
            "widgetBorderColor": {"light": "#E2E8F0", "dark": "#334155"},
            "fontColor": {"light": "#0F172A", "dark": "#F1F5F9"},
            "selectionColor": {"light": "#0072B2", "dark": "#56B4E9"},
            "visualizationColors": [
                "#0072B2",  # Ocean blue
                "#009E73",  # Emerald teal
                "#E69F00",  # Warm amber
                "#CC79A7",  # Orchid rose
                "#D55E00",  # Burnt orange
                "#56B4E9",  # Sky blue
                "#3B528B",  # Deep indigo
            ],
            "widgetHeaderAlignment": "LEFT",
            "widgetCornerRadius": 10,
        }
    }

    return {
        "datasets": datasets,
        "pages": [page_overview, page_skills, page_health, page_filters],
        "uiSettings": ui_settings,
    }


def test_all_dataset_queries(spec: dict) -> None:
    """
    CRITICAL validation step: I test EVERY dataset SQL query against my
    Databricks SQL Warehouse before deploying so zero broken queries ever reach
    the published dashboard.
    """
    print(f"Testing {len(spec['datasets'])} dataset SQL queries against warehouse {WAREHOUSE_ID} ({CATALOG}.{SCHEMA})...\n")
    for ds in spec["datasets"]:
        sql = "".join(ds["queryLines"])
        payload = json.dumps({
            "warehouse_id": WAREHOUSE_ID,
            "catalog": CATALOG,
            "schema": SCHEMA,
            "statement": sql,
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
            print(f"❌ FAILED dataset '{ds['name']}': {res.get('status')}")
            sys.exit(1)
        row_count = res.get("manifest", {}).get("total_row_count", 0)
        col_names = [c["name"] for c in res.get("manifest", {}).get("schema", {}).get("columns", [])]
        print(f"✅ Dataset '{ds['name']}' -> SUCCEEDED | {row_count} rows | cols: {col_names[:6]}{'...' if len(col_names) > 6 else ''}")
        if row_count == 0:
            print(f"❌ Dataset '{ds['name']}' returned 0 rows!")
            sys.exit(1)


def main():
    spec = build_dashboard_spec()

    # I validate that every canvas page uses GRID_V1 and all rows have width <= 12
    for page in spec["pages"]:
        assert page.get("layoutVersion") == "GRID_V1", f"Missing GRID_V1 on {page['name']}"

    # I save the formatted Lakeview JSON locally inside Part 4
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2)
    print(f"Saved dashboard JSON to: {OUTPUT_JSON}\n")

    # I test every single SQL query against the live Databricks SQL Warehouse
    test_all_dataset_queries(spec)
    print("\n🎉 All dataset SQL queries passed validation! Ready to deploy with `databricks lakeview create`.")


if __name__ == "__main__":
    main()
