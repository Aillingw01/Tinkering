#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# KEYNOTE: run_project.sh
# This is the one-command way to run the whole project. It picks the input
# file of requisitions (or uses the sample data), then runs the three stages
# of workflow.py in order: set up the database, decide the specimen type and
# priority of every requisition, and export the report. It finishes by
# printing how many specimens of each type arrived, which forms pointed to
# more than one type, and where the report was saved.
# ---------------------------------------------------------------------------
# Usage: bash run_project.sh [requisitions.csv] [output-folder]

# Stop the script as soon as any command fails
set -e

# The folder that holds this script, so it works from any directory
root=$(dirname "$0")

# Use the sample data for any input that is not given
forms=${1:-$root/data/requisitions.csv}
output=${2:-$root/output}

# Use the Python named in $PYTHON, or python3 if none is set
python=${PYTHON:-python3}

# Each run replaces the previous database and report.
# Remove the old report first, so a failed run can't leave old results behind.
mkdir -p "$output"
rm -f "$output/review.csv"

echo "Preparing the database..."
"$python" "$root/workflow.py" setup "$output/review.sqlite3" "$root/schema.sql"

echo "Checking requisitions..."
"$python" "$root/workflow.py" check "$output/review.sqlite3" "$forms"

echo "Exporting the report..."
"$python" "$root/workflow.py" report "$output/review.sqlite3" "$output/review.csv"
