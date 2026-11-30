#!/usr/bin/env bash
# ==============================================================================
# Part 6 - Step 1: Deploy SwipeHire Streamlit App to Databricks Apps
# ==============================================================================
# This script automates the full production deployment of my SwipeHire app:
#   1. Creates the Databricks App ("swipehire-job-market") attached to my
#      Serverless Starter SQL Warehouse ('sql-warehouse' resource, CAN_USE).
#   2. Fetches the App's auto-created Service Principal ID and grants it exact
#      least-privilege Unity Catalog permissions on workspace.jm_gold (SELECT on
#      the schema + MODIFY on app_swipes so right/left swipes save to Delta!).
#   3. Seeds 4 demo recruiter right-swipes on CAND-ROSI's top Data Engineering
#      jobs (only if app_swipes is empty) so live Mutual Matches work immediately!
#   4. Uploads the app folder to Databricks Workspace and deploys it.

set -euo pipefail

DATABRICKS_BIN="$HOME/.local/bin/databricks"
PROFILE="job-market"
APP_NAME="swipehire-job-market"
WAREHOUSE_ID="f385f8c8f120d20d"
WS_APP_DIR="/Workspace/Users/rosisaracheva@gmail.com/Job_Market_Project/swipehire_app"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== 1. Check or Create Databricks App ($APP_NAME) ==="
if "$DATABRICKS_BIN" apps get "$APP_NAME" --profile "$PROFILE" > /dev/null 2>&1; then
  echo "ℹ️  App '$APP_NAME' already exists — proceeding to permissions & redeploy."
else
  echo "🚀 Creating Databricks App '$APP_NAME' with attached SQL Warehouse..."
  "$DATABRICKS_BIN" apps create \
    --profile "$PROFILE" \
    --json "{
      \"name\": \"$APP_NAME\",
      \"description\": \"SwipeHire — Two-Sided Data Engineering Job Market Matcher\",
      \"resources\": [
        {
          \"name\": \"sql-warehouse\",
          \"sql_warehouse\": {
            \"id\": \"$WAREHOUSE_ID\",
            \"permission\": \"CAN_USE\"
          }
        }
      ]
    }" > /dev/null
  echo "✅ App created!"
fi

echo "=== 2. Grant Least-Privilege Unity Catalog Permissions to App Service Principal ==="
APP_JSON=$("$DATABRICKS_BIN" apps get "$APP_NAME" --profile "$PROFILE" -o json)
SP_ID=$(python3 -c "import sys, json; print(json.load(sys.stdin)['service_principal_client_id'])" <<< "$APP_JSON")
APP_URL=$(python3 -c "import sys, json; print(json.load(sys.stdin).get('url', ''))" <<< "$APP_JSON")
echo "Service Principal ID: $SP_ID"

python3 - "$DATABRICKS_BIN" "$PROFILE" "$WAREHOUSE_ID" "$SP_ID" <<'EOF'
import json, subprocess, sys

cli, profile, wh, sp = sys.argv[1:5]

def run_sql(stmt):
    payload = json.dumps({
        "warehouse_id": wh,
        "catalog": "workspace",
        "schema": "jm_gold",
        "statement": stmt,
        "wait_timeout": "50s",
        "on_wait_timeout": "CONTINUE",
    })
    out = subprocess.check_output(
        [cli, "api", "post", "/api/2.0/sql/statements", "--profile", profile, "--json", payload],
        text=True,
    )
    res = json.loads(out)
    state = res.get("status", {}).get("state")
    if state != "SUCCEEDED":
        raise RuntimeError(f"SQL failed ({state}): {stmt}\n{res.get('status')}")
    return res

# Grant minimum required Unity Catalog permissions for SwipeHire to read Gold & write swipes
for stmt in [
    f"GRANT USE CATALOG ON CATALOG workspace TO `{sp}`",
    f"GRANT USE SCHEMA ON SCHEMA workspace.jm_gold TO `{sp}`",
    f"GRANT SELECT ON SCHEMA workspace.jm_gold TO `{sp}`",
    f"GRANT MODIFY ON TABLE workspace.jm_gold.app_swipes TO `{sp}`",
]:
    run_sql(stmt)
    print(f"  ✅ {stmt}")

# Seed 4 demo recruiter right-swipes on CAND-ROSI's top Data Engineering jobs if app_swipes is empty
cnt_res = run_sql("SELECT COUNT(*) FROM workspace.jm_gold.app_swipes")
existing = int(cnt_res["result"]["data_array"][0][0])
if existing == 0:
    run_sql("""
        INSERT INTO workspace.jm_gold.app_swipes (swipe_id, actor_role, candidate_id, job_id, direction, swiped_at)
        SELECT
            CONCAT('demo-rec-', ROW_NUMBER() OVER (ORDER BY match_score DESC, matching_skill_count DESC)),
            'recruiter',
            'CAND-ROSI',
            job_id,
            'right',
            '2026-11-30T15:30:00Z'
        FROM workspace.jm_gold.fact_job_candidate_match
        WHERE candidate_id = 'CAND-ROSI' AND is_data_role = true
        ORDER BY match_score DESC, matching_skill_count DESC
        LIMIT 4
    """)
    print("  ✅ Seeded 4 demo recruiter likes on CAND-ROSI's top Data Roles (for live Mutual Match celebration!)")
else:
    print(f"  ℹ️  app_swipes already has {existing} rows — skipping demo seed.")
EOF

echo "=== 3. Upload App Source Code to Databricks Workspace ==="
# I copy only the clean app files (+ .streamlit theme config + Databricks requirements) into a temp staging folder
STAGE_DIR=$(mktemp -d)
trap 'rm -rf "$STAGE_DIR"' EXIT
cp "$SCRIPT_DIR/app.py" "$SCRIPT_DIR/backend.py" "$SCRIPT_DIR/app.yaml" "$STAGE_DIR/"
cp "$SCRIPT_DIR/requirements-databricks.txt" "$STAGE_DIR/requirements.txt"
cp -r "$SCRIPT_DIR/.streamlit" "$STAGE_DIR/"

"$DATABRICKS_BIN" workspace mkdirs --profile "$PROFILE" "$WS_APP_DIR"
"$DATABRICKS_BIN" workspace import-dir --profile "$PROFILE" "$STAGE_DIR" "$WS_APP_DIR" --overwrite

echo "=== 4. Deploy & Start SwipeHire App ==="
"$DATABRICKS_BIN" apps deploy "$APP_NAME" \
  --profile "$PROFILE" \
  --source-code-path "$WS_APP_DIR"

echo ""
echo "🎉 SwipeHire App deployed successfully!"
echo "   Live App URL: $APP_URL"
