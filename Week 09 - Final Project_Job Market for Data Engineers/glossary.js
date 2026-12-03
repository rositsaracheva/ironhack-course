/*
 * Shared Plain-English Glossary for presentation.html & presenter_notes.html
 * Click any subtly dotted-underlined technical term to see a simple English definition
 * plus how it is used in SwipeHire.
 */
(function () {
  const GLOSSARY = [
    {
      patterns: ["orphan foreign keys", "orphan foreign key"],
      term: "Orphan Foreign Key",
      simple: "A broken link between two tables — when a row points to an ID (like company #999) that does not actually exist in the other table.",
      project: "My DQ-10 and DQ-11 checks prove there are 0 orphan keys linking jobs to companies or skills."
    },
    {
      patterns: ["Referential Integrity"],
      term: "Referential Integrity",
      simple: "Making sure every link (ID) between two tables is valid and matches a real record — no broken pointers.",
      project: "Every company_key and skill_key in my Gold tables matches a real row in dim_company and dim_skill."
    },
    {
      patterns: ["Kimball Star Schema", "Star Schema"],
      term: "Kimball Star Schema",
      simple: "A clean way to organize analytics tables like a star: one central Fact table with numbers/events surrounded by flat Dimension tables (Who, Where, When, What) just 1 join away.",
      project: "In Gold, fact_job_posting sits in the center surrounded by dim_company, dim_location, dim_date, and dim_skill."
    },
    {
      patterns: ["Medallion Architecture", "Medallion"],
      term: "Medallion Architecture",
      simple: "Organizing data into 3 progressive quality layers: Bronze (raw untouched data), Silver (cleaned & deduplicated), and Gold (modeled and ready for dashboards & apps).",
      project: "My three Unity Catalog schemas are jm_bronze, jm_silver, and jm_gold."
    },
    {
      patterns: ["Data Quality Gate", "DQ Gate", "Quality Gate"],
      term: "Data Quality Gate",
      simple: "An automatic checkpoint that tests your data after cleaning; if any test fails, it stops the pipeline so broken data never reaches users.",
      project: "Task 4 runs 12 SQL checks and blocks Task 5 (Match Engine) automatically if even 1 check fails."
    },
    {
      patterns: ["Unity Catalog Volume", "UC Volume"],
      term: "Unity Catalog Volume",
      simple: "A secure, governed folder inside Databricks Unity Catalog made for storing raw non-table files (like JSON, CSV, or PDFs).",
      project: "NiFi's raw JSON snapshots are uploaded into workspace.jm_bronze.raw_files before Bronze reads them."
    },
    {
      patterns: ["Unity Catalog"],
      term: "Unity Catalog",
      simple: "Databricks' central governance layer that organizes all tables and files in a 3-level hierarchy (Catalog → Schema → Table/Volume) and controls who has permission to read or write them.",
      project: "All 13 Gold tables, Silver/Bronze tables, and raw_files live inside workspace.jm_* under Unity Catalog."
    },
    {
      patterns: ["Serverless SQL Warehouse", "SQL Warehouse"],
      term: "Serverless SQL Warehouse",
      simple: "A fast, SQL-only query engine managed by Databricks that wakes up automatically in seconds to power dashboards and apps, then sleeps when idle.",
      project: "Powers my 3-page BI Dashboard and the live Databricks Apps version of SwipeHire."
    },
    {
      patterns: ["Serverless"],
      term: "Serverless Compute",
      simple: "Cloud compute managed completely by Databricks — it starts in seconds when you run code and turns off automatically when finished, so you never configure or babysit servers.",
      project: "All 5 notebooks and my daily scheduled Lakeflow Job run on Serverless compute."
    },
    {
      patterns: ["Lakeflow Jobs", "Lakeflow Job"],
      term: "Databricks Lakeflow Jobs",
      simple: "Databricks' built-in workflow scheduler that connects multiple notebooks into one automated pipeline with order dependencies, schedules, and retries (like Airflow, but native to Databricks).",
      project: "Runs my 5-task pipeline automatically every morning at 07:00 Europe/Madrid."
    },
    {
      patterns: ["Lakehouse"],
      term: "Lakehouse",
      simple: "A modern data platform that combines the cheap, flexible storage of a Data Lake (raw files) with the reliability, speed, and SQL structure of a Data Warehouse.",
      project: "Databricks + Delta Lake acts as my Lakehouse from raw JSON all the way to Gold Star Schema."
    },
    {
      patterns: ["Delta tables", "Delta table", "Delta Lake"],
      term: "Delta Table (Delta Lake)",
      simple: "Databricks' standard table format: fast Parquet files upgraded with database superpowers — safe ACID transactions, schema checks, version history, and INSERT/DELETE support.",
      project: "Used for all Bronze, Silver, and Gold tables — including live swipe write-back into app_swipes."
    },
    {
      patterns: ["bridge table", "bridge_job_skill"],
      term: "Bridge Table",
      simple: "A helper table that connects two tables when they have a many-to-many relationship, preventing duplicate rows or double-counted numbers.",
      project: "bridge_job_skill connects 499 jobs to 54 skills (1,270 links) without duplicating job salaries."
    },
    {
      patterns: ["many-to-many"],
      term: "Many-to-Many Relationship",
      simple: "When one item on the left links to multiple items on the right AND vice versa (e.g., 1 job asks for many skills, and 1 skill appears in many jobs).",
      project: "Solved cleanly in Gold using bridge_job_skill."
    },
    {
      patterns: ["surrogate keys", "surrogate key"],
      term: "Surrogate Key",
      simple: "A clean, system-generated ID (like company_key or skill_key) used to join tables reliably instead of messy text names.",
      project: "Generated in Gold for dim_company, dim_location, dim_skill, and dim_date."
    },
    {
      patterns: ["Grain"],
      term: "Fact Table Grain",
      simple: "What one single row in a Fact table represents — the exact level of detail.",
      project: "In fact_job_posting, the grain is strictly 1 row = 1 unique job posting (499 rows)."
    },
    {
      patterns: ["Completeness"],
      term: "Completeness (Data Quality)",
      simple: "Checking that no expected data is missing — all tables and sources actually have rows and nothing got silently dropped.",
      project: "DQ-01 to DQ-03 verify all 4 Bronze sources are non-empty and Gold has the exact same row count as Silver."
    },
    {
      patterns: ["Uniqueness"],
      term: "Uniqueness (Data Quality)",
      simple: "Checking that primary keys or IDs never appear twice — zero duplicate rows.",
      project: "DQ-04 to DQ-06 verify 0 duplicate job_id, company_key, or skill_key values."
    },
    {
      patterns: ["Validity"],
      term: "Validity (Data Quality)",
      simple: "Checking that values make logical sense and follow allowed rules (no blanks in required fields, no impossible numbers like €50 million salary).",
      project: "DQ-07 to DQ-09 verify no null titles, valid work_mode values, and realistic EUR salaries (€5k–€1M, min ≤ max)."
    },
    {
      patterns: ["Attribution"],
      term: "Source Attribution",
      simple: "Giving visible credit and a clickable link back to the original job board that provided the listing.",
      project: "Required by RemoteOK & Jobicy terms, displayed on every SwipeHire card, and checked automatically by DQ-12."
    },
    {
      patterns: ["Lineage"],
      term: "Data Lineage",
      simple: "Tracking where every piece of data came from and when it arrived (source name, exact filename, and timestamp).",
      project: "Every Bronze row stores source_name, source_file, and ingested_at so any job can be traced back to its exact NiFi file."
    },
    {
      patterns: ["Lossless"],
      term: "Lossless Storage",
      simple: "Keeping 100% of the original raw data untouched without deleting or altering any fields.",
      project: "Bronze stores every raw API job as raw_payload JSON so we can always re-process if we add new cleaning rules later."
    },
    {
      patterns: ["Deduplication", "Deduplicates", "deduplicated", "deduplicating"],
      term: "Deduplication",
      simple: "Finding and removing repeated copies of the same record so each unique item is only counted once.",
      project: "Silver reduces 503 raw jobs → 499 unique jobs by normalized (company, title), always keeping the richest copy."
    },
    {
      patterns: ["EUR-normalised", "Normalisation", "normalises", "normalised", "normalized"],
      term: "Data Normalisation",
      simple: "Converting messy data from different formats/units onto one single consistent standard so everything can be compared fairly.",
      project: "Silver converts hourly (×2,080) & monthly (×12) pay across USD/GBP/CAD/PLN into one unit: Annual EUR (€/year)."
    },
    {
      patterns: ["word-boundary regexes", "Regex"],
      term: "Regex (Regular Expressions)",
      simple: "A pattern-matching mini-language used to search for exact words inside text — 'word-boundary' means matching 'SQL' or 'Go' as whole words, not accidentally inside 'Google' or 'Good'.",
      project: "Silver uses word-boundary regexes to extract 54 clean tech skills from messy job descriptions."
    },
    {
      patterns: ["Process Groups", "Process Group"],
      term: "NiFi Process Group",
      simple: "A reusable folder/box on the Apache NiFi canvas that groups related processors together into one clean module.",
      project: "I built 1 Process Group for Jobicy and cloned it cleanly for RemoteOK, Arbeitnow, and Himalayas."
    },
    {
      patterns: ["Provenance"],
      term: "Data Provenance (NiFi)",
      simple: "NiFi's built-in audit trail that records every single step, timestamp, and size of every file moving through your flow.",
      project: "Lets me inspect exactly what each API returned and troubleshoot any failed download visually."
    },
    {
      patterns: ["Decoupled ingestion", "decoupling ingestion"],
      term: "Decoupled Ingestion",
      simple: "Separating the tool that fetches raw data (NiFi) from the engine that cleans & analyzes it (Databricks), so each tool does what it's best at independently.",
      project: "If an external API is slow or down, NiFi handles retries without wasting Databricks Spark compute."
    },
    {
      patterns: ["DAG"],
      term: "DAG (Directed Acyclic Graph)",
      simple: "A step-by-step workflow chart where tasks run strictly in order (A → B → C) and never loop backwards in circles.",
      project: "My 5-task Databricks Job runs Bronze → Silver → Gold → DQ Gate → Match Engine strictly in sequence."
    },
    {
      patterns: ["cron scheduling", "cron schedule", "cron"],
      term: "Cron Schedule",
      simple: "A standard timer expression that tells a computer the exact recurring time to run a job automatically.",
      project: "My Databricks Job uses '0 0 7 * * ?' to run automatically every morning at 07:00 Europe/Madrid."
    },
    {
      patterns: ["RuntimeError"],
      term: "RuntimeError",
      simple: "A Python error intentionally raised in code to immediately stop execution and signal that something failed.",
      project: "Task 4 raises RuntimeError if any DQ check fails, turning the task red and blocking Task 5."
    },
    {
      patterns: ["Fail-Safe"],
      term: "Fail-Safe Design",
      simple: "Designing a system so that if something goes wrong, it fails safely without corrupting or overwriting good data.",
      project: "If a DQ check fails, SwipeHire keeps yesterday's verified matches instead of loading broken data."
    },
    {
      patterns: ["Service Principal"],
      term: "Service Principal",
      simple: "A dedicated robot/app identity (instead of a personal human login) that Databricks gives to an app so you can grant it strict, limited permissions.",
      project: "SwipeHire's Service Principal only has SELECT on jm_gold and MODIFY on app_swipes — nothing else."
    },
    {
      patterns: ["least-privilege"],
      term: "Least-Privilege Access",
      simple: "A security best practice: give an app or user ONLY the minimum permissions it needs to work, and nothing more.",
      project: "SwipeHire can read Gold tables and write to app_swipes, but cannot edit Bronze, Silver, or drop tables."
    },
    {
      patterns: ["SSO"],
      term: "SSO (Single Sign-On)",
      simple: "Requiring users to sign in with a company/workspace account before they can open an app.",
      project: "Databricks Apps requires workspace SSO, which is why I also built a zero-login public mirror on Streamlit Cloud."
    },
    {
      patterns: ["OAuth"],
      term: "OAuth Authentication",
      simple: "A modern, secure login method where you sign in through your browser without ever saving raw passwords or static secret tokens in code.",
      project: "My Databricks CLI profile 'job-market' uses OAuth so zero secrets are ever stored in GitHub."
    },
    {
      patterns: ["Dual-Mode"],
      term: "Dual-Mode Architecture",
      simple: "One single codebase that automatically detects where it is running and switches its data backend accordingly.",
      project: "backend.py uses live Databricks SQL when inside Databricks Apps, and automatically switches to JSON snapshots + session state on the public phone link."
    },
    {
      patterns: ["session state"],
      term: "Session State (Streamlit)",
      simple: "Private temporary memory stored per browser tab/visitor while they use a web app.",
      project: "On the public phone link, each classmate's swipes stay private in their own session state so 30 people don't overwrite each other."
    },
    {
      patterns: ["Synthetic personas", "synthetic"],
      term: "Synthetic Data / Personas",
      simple: "Realistic fake data generated by code (using a fixed random seed so it's reproducible) to test and demo safely without touching real people's private information.",
      project: "30 recruiter candidate profiles (CAND-001 to CAND-030) are synthetic and transparently labeled is_synthetic = true."
    },
    {
      patterns: ["GDPR", "PII"],
      term: "PII & GDPR",
      simple: "PII = Personally Identifiable Information (real names, emails, CVs). GDPR = Europe's strict data-privacy law protecting people's personal data.",
      project: "Using synthetic candidate personas guarantees 100% privacy compliance with zero real personal data."
    },
    {
      patterns: ["Auto Loader", "cloudFiles"],
      term: "Databricks Auto Loader (cloudFiles)",
      simple: "A Databricks feature that automatically watches a folder and processes ONLY brand-new files as they arrive, without re-reading old files.",
      project: "Planned future upgrade for Bronze ingestion when scaling from hundreds to millions of job postings."
    },
    {
      patterns: ["SCD Type 2"],
      term: "SCD Type 2 (Slowly Changing Dimension)",
      simple: "A Data Warehousing pattern that keeps full history over time by adding a new timestamped row whenever something changes, instead of overwriting the old row.",
      project: "Future improvement to track how Data Engineering salaries and top skills evolve month-over-month."
    },
    {
      patterns: ["Pagination", "paginated"],
      term: "API Pagination",
      simple: "Splitting large API results into multiple pages (like page 1, page 2, page 3) so you don't download 100,000 rows in one giant request.",
      project: "Arbeitnow and Himalayas support pagination; currently we ingest the latest batch and can loop pages in NiFi as a future upgrade."
    },
    {
      patterns: ["Incremental ingestion"],
      term: "Incremental Ingestion",
      simple: "Loading only NEW data that arrived since the last run, instead of re-loading the entire dataset from scratch every time.",
      project: "Future scaling upgrade using Databricks Auto Loader + Delta MERGE."
    },
    {
      patterns: ["Pre-aggregated", "Performance Aggregates"],
      term: "Pre-Aggregated Tables",
      simple: "Summary tables where totals and counts are already calculated ahead of time so dashboards load in milliseconds instead of recalculating on every click.",
      project: "agg_skill_demand (97 rows) and agg_skill_cooccurrence (344 skill pairs) power instant Dashboard & App charts."
    },
    {
      patterns: ["Co-occurring"],
      term: "Co-occurring Skill Pairs",
      simple: "Two skills that employers frequently ask for together in the exact same job posting (for example: Python + SQL, or Python + AWS).",
      project: "Calculated in Gold (agg_skill_cooccurrence) to show which tool combinations belong together."
    },
    {
      patterns: ["Namespace", "namespaces"],
      term: "Namespace / Prefixing",
      simple: "Adding a shared prefix to names so all objects from one project stay grouped together and never clash with another project.",
      project: "Prefixing schemas with jm_ (jm_bronze, jm_silver, jm_gold) keeps Job Market isolated inside the shared workspace catalog."
    },
    {
      patterns: ["PySpark"],
      term: "PySpark",
      simple: "The Python programming interface for Apache Spark — lets you clean, transform, and process large datasets in parallel inside Databricks.",
      project: "Used for Bronze ingestion, Silver cleaning/enrichment, Data Quality checks, and the Match Engine."
    },
    {
      patterns: ["Databricks CLI"],
      term: "Databricks CLI (Command Line Interface)",
      simple: "A terminal tool that lets you talk to Databricks from your Mac — uploading files, deploying apps, and creating scheduled jobs via scripts.",
      project: "Installed in ~/.local/bin/databricks with OAuth profile 'job-market' to automate uploads and deployments."
    },
    {
      patterns: ["APIs", "API"],
      term: "API (Application Programming Interface)",
      simple: "A special URL built for programs instead of human eyes — instead of a webpage with buttons, it returns clean raw data (usually JSON) directly to your pipeline.",
      project: "NiFi calls 4 free public job APIs: Jobicy, RemoteOK, Arbeitnow, and Himalayas."
    },
    {
      patterns: ["JSON"],
      term: "JSON (JavaScript Object Notation)",
      simple: "A lightweight, human-readable text format for structured data using key-value pairs (like {\"title\": \"Data Engineer\"}).",
      project: "All 4 APIs return JSON snapshots, which NiFi saves and Bronze loads untouched."
    },
    {
      patterns: ["Docker"],
      term: "Docker",
      simple: "A tool that runs software inside a neat, self-contained box ('container') so it works identically on any computer without messy manual installs.",
      project: "Runs Apache NiFi cleanly on my Mac on port 8444 via docker-compose.yml."
    },
    {
      patterns: ["HTML"],
      term: "HTML",
      simple: "The markup code (tags like <p>, <ul>, <strong>) used to format webpages — often left messy inside raw job descriptions from APIs.",
      project: "Silver strips all HTML tags so job descriptions read cleanly and regex skill matching stays accurate."
    },
    {
      patterns: ["ETL"],
      term: "ETL (Extract, Transform, Load)",
      simple: "The classic 3-step Data Engineering process: Extract raw data from sources, Transform/clean it, and Load it into analytics tables.",
      project: "NiFi Extracts from 4 APIs; Databricks Transforms in Bronze→Silver→Gold and Loads ready-to-use tables."
    }
  ];

  // Inject CSS for clickable terms & definition modal
  const style = document.createElement("style");
  style.textContent = `
    .g-term {
      border-bottom: 1.5px dotted currentColor;
      cursor: help;
      border-radius: 3px;
      padding: 0 1px;
      transition: background 0.15s ease, color 0.15s ease;
    }
    .g-term:hover {
      background: rgba(56, 189, 248, 0.22);
    }
    .g-modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.58);
      backdrop-filter: blur(4px);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 9999;
      padding: 20px;
    }
    .g-modal-backdrop.open { display: flex; }
    .g-modal-card {
      background: #ffffff;
      color: #0f172a;
      max-width: 520px;
      width: 100%;
      border-radius: 18px;
      padding: 22px 24px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
      border: 1px solid #e2e8f0;
      animation: gPop 0.16s ease-out;
    }
    @keyframes gPop {
      from { transform: scale(0.95); opacity: 0; }
      to { transform: scale(1); opacity: 1; }
    }
    .g-modal-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 10px;
    }
    .g-modal-badge {
      font-size: 0.72rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #0072b2;
      background: #e0f2fe;
      padding: 4px 10px;
      border-radius: 999px;
    }
    .g-modal-close {
      background: #f1f5f9;
      color: #334155;
      border: none;
      border-radius: 999px;
      width: 30px;
      height: 30px;
      font-size: 1rem;
      font-weight: 800;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }
    .g-modal-close:hover { background: #e2e8f0; }
    .g-modal-title {
      font-size: 1.32rem;
      font-weight: 800;
      color: #0f172a;
      margin-bottom: 10px;
    }
    .g-modal-simple {
      font-size: 1.02rem;
      line-height: 1.6;
      color: #1e293b;
      margin-bottom: 14px;
    }
    .g-modal-project {
      background: #f0fdf4;
      border-left: 4px solid #059669;
      padding: 10px 14px;
      border-radius: 10px;
      font-size: 0.92rem;
      line-height: 1.5;
      color: #065f46;
    }
  `;
  document.head.appendChild(style);

  // Create reusable modal
  const backdrop = document.createElement("div");
  backdrop.className = "g-modal-backdrop";
  backdrop.innerHTML = `
    <div class="g-modal-card" role="dialog" aria-modal="true">
      <div class="g-modal-head">
        <span class="g-modal-badge">📖 Simple English Definition</span>
        <button class="g-modal-close" aria-label="Close definition">✕</button>
      </div>
      <div class="g-modal-title" id="gTitle"></div>
      <div class="g-modal-simple" id="gSimple"></div>
      <div class="g-modal-project" id="gProject"></div>
    </div>
  `;
  document.body.appendChild(backdrop);

  const gTitle = backdrop.querySelector("#gTitle");
  const gSimple = backdrop.querySelector("#gSimple");
  const gProject = backdrop.querySelector("#gProject");
  const gClose = backdrop.querySelector(".g-modal-close");

  function openDefinition(entry) {
    gTitle.textContent = entry.term;
    gSimple.textContent = entry.simple;
    gProject.innerHTML = `<strong>In my project:</strong> ${entry.project}`;
    backdrop.classList.add("open");
  }
  function closeDefinition() {
    backdrop.classList.remove("open");
  }

  gClose.addEventListener("click", closeDefinition);
  backdrop.addEventListener("click", (e) => {
    if (e.target === backdrop) closeDefinition();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && backdrop.classList.contains("open")) {
      closeDefinition();
    }
  });

  // Build one compiled regex sorted longest-first so multi-word terms win
  const lookup = new Map();
  const allPatterns = [];
  GLOSSARY.forEach((entry) => {
    entry.patterns.forEach((p) => {
      lookup.set(p.toLowerCase(), entry);
      allPatterns.push(p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    });
  });
  allPatterns.sort((a, b) => b.length - a.length);
  const masterRegex = new RegExp(`\\b(${allPatterns.join("|")})\\b`, "gi");

  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "SVG", "TEXTAREA", "INPUT", "BUTTON", "A", "CODE"]);

  function annotateGlossary(rootEl) {
    if (!rootEl) return;
    const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        let parent = node.parentNode;
        while (parent && parent !== rootEl) {
          if (SKIP_TAGS.has(parent.tagName) || (parent.classList && parent.classList.contains("g-term"))) {
            return NodeFilter.FILTER_REJECT;
          }
          parent = parent.parentNode;
        }
        return masterRegex.test(node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });

    const textNodes = [];
    let current;
    while ((current = walker.nextNode())) {
      masterRegex.lastIndex = 0;
      textNodes.push(current);
    }

    textNodes.forEach((node) => {
      const text = node.nodeValue;
      masterRegex.lastIndex = 0;
      const frag = document.createDocumentFragment();
      let lastIdx = 0;
      let match;

      while ((match = masterRegex.exec(text)) !== null) {
        if (match.index > lastIdx) {
          frag.appendChild(document.createTextNode(text.slice(lastIdx, match.index)));
        }
        const matchedText = match[0];
        const entry = lookup.get(matchedText.toLowerCase());
        if (entry) {
          const span = document.createElement("span");
          span.className = "g-term";
          span.textContent = matchedText;
          span.title = "Click for simple English definition";
          span.addEventListener("click", (e) => {
            e.stopPropagation();
            openDefinition(entry);
          });
          frag.appendChild(span);
        } else {
          frag.appendChild(document.createTextNode(matchedText));
        }
        lastIdx = match.index + matchedText.length;
      }

      if (lastIdx < text.length) {
        frag.appendChild(document.createTextNode(text.slice(lastIdx)));
      }
      node.parentNode.replaceChild(frag, node);
    });
  }

  window.annotateGlossary = annotateGlossary;

  // Auto-run once DOM is ready
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => annotateGlossary(document.body));
  } else {
    annotateGlossary(document.body);
  }
})();
