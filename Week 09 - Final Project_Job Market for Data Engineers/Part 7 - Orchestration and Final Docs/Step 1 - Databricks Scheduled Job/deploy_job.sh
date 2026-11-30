#!/usr/bin/env bash
# ==============================================================================
# Part 7 - Step 1: Create & Trigger My End-to-End Databricks Lakeflow Job
# ==============================================================================
# I run this script to deploy my 5-task Serverless Databricks Job DAG:
#   01_bronze_ingest -> 02_silver_transform -> 03_gold_star_schema
#     -> 04_data_quality_gate -> 05_match_engine
# It runs automatically every day at 07:00 Europe/Madrid, and I also trigger
# one test run immediately to verify all 5 green tasks end-to-end!

set -euo pipefail

DATABRICKS_BIN="$HOME/.local/bin/databricks"
PROFILE="job-market"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
JOB_JSON="$SCRIPT_DIR/job_definition.json"
ID_FILE="$SCRIPT_DIR/.job_id"

if [ -f "$ID_FILE" ]; then
  JOB_ID="$(cat "$ID_FILE")"
  echo "🔄 Updating existing Databricks Job ($JOB_ID)..."
  RESET_PAYLOAD=$(python3 -c "import json, sys; print(json.dumps({'job_id': int(sys.argv[1]), 'new_settings': json.load(open(sys.argv[2]))}))" "$JOB_ID" "$JOB_JSON")
  "$DATABRICKS_BIN" jobs reset --profile "$PROFILE" --json "$RESET_PAYLOAD" > /dev/null
else
  echo "🚀 Creating 5-task Serverless Databricks Job..."
  CREATE_OUT=$("$DATABRICKS_BIN" jobs create --profile "$PROFILE" --json "@$JOB_JSON" -o json)
  JOB_ID=$(python3 -c "import sys, json; print(json.load(sys.stdin)['job_id'])" <<< "$CREATE_OUT")
  echo "$JOB_ID" > "$ID_FILE"
fi

echo "✅ Databricks Job ready! Job ID: $JOB_ID"
echo "   View DAG in Databricks: https://dbc-9044289c-3f13.cloud.databricks.com/jobs/${JOB_ID}?o=7474645737278966"

echo ""
echo "▶️  Triggering an immediate end-to-end test run..."
RUN_OUT=$("$DATABRICKS_BIN" jobs run-now "$JOB_ID" --profile "$PROFILE" --no-wait -o json)
RUN_ID=$(python3 -c "import sys, json; print(json.load(sys.stdin)['run_id'])" <<< "$RUN_OUT")
echo "🚀 Test Run started! Run ID: $RUN_ID"
echo "   Watch live DAG run: https://dbc-9044289c-3f13.cloud.databricks.com/jobs/${JOB_ID}/runs/${RUN_ID}?o=7474645737278966"
