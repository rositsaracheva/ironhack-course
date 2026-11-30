#!/usr/bin/env bash
# ==============================================================================
# Part 1 - Step 9: Upload Raw JSON Files from NiFi to Databricks Volume
# ==============================================================================
# Because Databricks Free Edition blocks arbitrary outbound API calls, Apache
# NiFi runs locally on my Mac to fetch the 4 job APIs into data/raw/<source>/.
# I run this script to upload all raw JSON snapshots into my Databricks Unity
# Catalog Volume (/Volumes/workspace/jm_bronze/raw_files/<source>/), where my
# Bronze layer notebook in Part 2 will read them with Spark.

# Exit immediately if any command fails so I never miss a silent upload error
set -euo pipefail

# I point to my Databricks CLI installed in ~/.local/bin and use my "job-market" profile
DATABRICKS_BIN="$HOME/.local/bin/databricks"
PROFILE="job-market"

# I resolve paths relative to this script so it still works if I move the project folder
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RAW_LOCAL_DIR="$SCRIPT_DIR/../Step 5 - NiFi Docker Setup/data/raw"
VOLUME_TARGET="dbfs:/Volumes/workspace/jm_bronze/raw_files"

# I loop over each of my 4 job sources so only real JSON folders are uploaded (skipping .gitkeep)
for SOURCE in jobicy remoteok arbeitnow himalayas; do
  SRC_DIR="$RAW_LOCAL_DIR/$SOURCE"

  if [ ! -d "$SRC_DIR" ]; then
    echo "⚠️  Skipping $SOURCE — local folder not found: $SRC_DIR"
    continue
  fi

  echo "⬆️  Uploading $SOURCE raw JSON files to $VOLUME_TARGET/$SOURCE ..."
  # --recursive copies all files inside the source subfolder
  # --overwrite replaces files with the same filename if I re-run the script
  "$DATABRICKS_BIN" fs cp \
    --profile "$PROFILE" \
    --recursive \
    --overwrite \
    "$SRC_DIR" \
    "$VOLUME_TARGET/$SOURCE"
done

echo ""
echo "✅ Upload finished! Verifying folders inside $VOLUME_TARGET:"
"$DATABRICKS_BIN" fs ls --profile "$PROFILE" "$VOLUME_TARGET"
