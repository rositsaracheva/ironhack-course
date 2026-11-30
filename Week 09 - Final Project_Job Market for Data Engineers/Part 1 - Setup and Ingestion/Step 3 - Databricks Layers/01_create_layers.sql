-- =============================================================================
-- Part 1 - Step 3: Create the Bronze / Silver / Gold layers in Databricks
-- Project: Job Market Analytics Pipeline for Data Engineers (remote jobs)
-- =============================================================================
-- I run this script in the Databricks SQL Editor (left menu -> SQL Editor).
-- I use the "workspace" catalog (my own catalog in Databricks Free Edition) and
-- the prefix "jm_" (job market) so these tables never mix with my other projects.

-- I create the Bronze schema, where I keep the raw data exactly as it arrives
-- from the APIs, without changing anything, so I can always re-process it.
CREATE SCHEMA IF NOT EXISTS workspace.jm_bronze
COMMENT 'Bronze layer: raw job postings exactly as received from the APIs';

-- I create the Silver schema, where I keep the cleaned and standardised data
-- (duplicates removed, salaries normalised, skills extracted).
CREATE SCHEMA IF NOT EXISTS workspace.jm_silver
COMMENT 'Silver layer: cleaned, deduplicated job postings with skills extracted';

-- I create the Gold schema, where I keep the final tables (star schema and
-- match tables) that the dashboard and the swipe app read from.
CREATE SCHEMA IF NOT EXISTS workspace.jm_gold
COMMENT 'Gold layer: star schema and match tables ready for analytics';

-- I create a volume, which is a folder inside Databricks for FILES (not tables).
-- NiFi runs on my Mac, so I will upload its raw JSON files into this volume.
CREATE VOLUME IF NOT EXISTS workspace.jm_bronze.raw_files
COMMENT 'Landing area for raw JSON files coming from NiFi';

-- I check that the three schemas exist (I should see jm_bronze, jm_silver, jm_gold)
SHOW SCHEMAS IN workspace LIKE 'jm_*';
