#!/usr/bin/env bash
# ==============================================================================
# Part 4 - Step 1: Deploy & Publish my Databricks AI/BI Dashboard (Lakeview)
# ==============================================================================
# I run this script AFTER build_and_test_dashboard.py validates every SQL query.
# It deploys job_market_dashboard.lvdash.json into my Databricks Workspace folder
# (/Workspace/Users/rosisaracheva@gmail.com/Job_Market_Project) and publishes it
# on my Serverless Starter SQL Warehouse with embedded credentials so anyone
# with the published link can explore the dashboard cleanly.

set -euo pipefail

DATABRICKS_BIN="$HOME/.local/bin/databricks"
PROFILE="job-market"
WAREHOUSE_ID="f385f8c8f120d20d"
CATALOG="workspace"
SCHEMA="jm_gold"
PARENT_PATH="/Workspace/Users/rosisaracheva@gmail.com/Job_Market_Project"
DISPLAY_NAME="Part 4 - Job Market Analytics Dashboard"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DASHBOARD_JSON="$SCRIPT_DIR/job_market_dashboard.lvdash.json"
ID_FILE="$SCRIPT_DIR/.dashboard_id"

# Make sure the parent workspace folder exists before creating the dashboard
"$DATABRICKS_BIN" workspace mkdirs --profile "$PROFILE" "$PARENT_PATH"

if [ -f "$ID_FILE" ]; then
  # If I already created the dashboard before, I UPDATE the same ID instead of creating duplicates
  DASHBOARD_ID="$(cat "$ID_FILE")"
  echo "🔄 Updating existing dashboard ($DASHBOARD_ID)..."
  "$DATABRICKS_BIN" lakeview update "$DASHBOARD_ID" \
    --profile "$PROFILE" \
    --dataset-catalog "$CATALOG" \
    --dataset-schema "$SCHEMA" \
    --serialized-dashboard "$(cat "$DASHBOARD_JSON")" > /dev/null
else
  # First-time deployment: create a brand-new Lakeview dashboard and capture its ID
  echo "🚀 Creating new Databricks AI/BI Dashboard..."
  CREATE_JSON=$("$DATABRICKS_BIN" lakeview create \
    --profile "$PROFILE" \
    --display-name "$DISPLAY_NAME" \
    --warehouse-id "$WAREHOUSE_ID" \
    --dataset-catalog "$CATALOG" \
    --dataset-schema "$SCHEMA" \
    --serialized-dashboard "$(cat "$DASHBOARD_JSON")" \
    --json "{\"parent_path\": \"$PARENT_PATH\"}" \
    -o json)
  DASHBOARD_ID=$(python3 -c "import sys, json; print(json.load(sys.stdin)['dashboard_id'])" <<< "$CREATE_JSON")
  echo "$DASHBOARD_ID" > "$ID_FILE"
fi

echo "📣 Publishing dashboard ($DASHBOARD_ID)..."
"$DATABRICKS_BIN" lakeview publish "$DASHBOARD_ID" \
  --profile "$PROFILE" \
  --warehouse-id "$WAREHOUSE_ID" \
  --embed-credentials

echo ""
echo "✅ Dashboard deployed & published!"
echo "   Draft URL:     https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/${DASHBOARD_ID}?o=7474645737278966"
echo "   Published URL: https://dbc-9044289c-3f13.cloud.databricks.com/dashboardsv3/${DASHBOARD_ID}/published?o=7474645737278966"
