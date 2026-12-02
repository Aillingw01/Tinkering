# ---------------------------------------------------------------------------
# KEYNOTE: workflow.py
# This file runs one batch of accessioning in three stages. "setup" builds
# empty tables from schema.sql. "check" reads the submitted forms, saves each
# one in the SQLite database, sends it through checker.py, and stores the
# specimen type, the priority comment, and the votes the checker returns.
# "report" exports the results as a CSV file a reviewer can open in Excel,
# prints how many specimens of each type arrived in the batch, and lists the
# forms that pointed to more than one type. run_project.sh runs the three
# stages in order.
# ---------------------------------------------------------------------------
"""Run the requisition review: setup, check, then report."""

import csv
import sqlite3
import sys

from checker import determine_type
from intake import FORM_LABELS
from rules import RULES

REPORT_FIELDS = ["requisition_id", "procedure", "tissue_source", "specimen_type",
                 "accessioner_comment", "type_evidence"]

USAGE = """Usage:
  python workflow.py setup DATABASE SCHEMA.sql
  python workflow.py check DATABASE REQUISITIONS.csv
  python workflow.py report DATABASE REPORT.csv"""


def read_csv(path, fields):
    # utf-8-sig skips the hidden marker Excel adds to the start of a CSV file.
    # strict=True stops on broken quoting instead of guessing.
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)

        # Check the header first, so a missing or extra column can't shift the answers
        header = reader.fieldnames
        if header is None or sorted(header) != sorted(fields):
            raise ValueError(path + ": expected columns " + ", ".join(fields))

        # A row with too many or too few cells is also a shifted row
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(path + ", line " + str(reader.line_num) + ": unexpected column count")
            rows.append(row)

    if len(rows) == 0:
        raise ValueError(path + ": no data rows")
    return rows


def setup_database(db, schema_path):
    # Run schema.sql, which removes the old tables and creates empty ones
    with open(schema_path, encoding="utf-8") as file:
        db.executescript(file.read())


def save_form(db, form):
    # Insert every box from the form.
    # The column names come from intake.py, with one ? placeholder per column.
    columns = ", ".join(FORM_LABELS)
    placeholders = ", ".join(["?"] * len(FORM_LABELS))
    values = []
    for field in FORM_LABELS:
        values.append(form[field])
    db.execute("INSERT INTO requisitions (" + columns + ") VALUES (" + placeholders + ")", values)


def check_forms(db, requisition_path):
    # Read the whole file before saving anything
    forms = read_csv(requisition_path, list(FORM_LABELS))

    try:
        for form in forms:
            save_form(db, form)

            # Decide the specimen type and store it with the accessioner comment
            determination = determine_type(form, RULES)
            db.execute("INSERT INTO determinations VALUES (?, ?, ?, ?)",
                       (form["requisition_id"], determination["specimen_type"],
                        determination["comment"], determination["evidence"]))

            # Store how many boxes pointed to each type, one row per type
            for specimen_type, boxes in determination["votes"].items():
                db.execute("INSERT INTO votes VALUES (?, ?, ?)",
                           (form["requisition_id"], specimen_type, boxes))

        # Save the whole batch at once
        db.commit()
    except Exception:
        # If anything failed partway through (such as a repeated requisition ID),
        # undo the whole run so nothing is half-saved
        db.rollback()
        raise
    return len(forms)


def export_report(db, output_path):
    # The report view in schema.sql joins each form to its decision
    rows = db.execute("SELECT * FROM report").fetchall()

    with open(output_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(REPORT_FIELDS)
        for row in rows:
            writer.writerow(row)
    return output_path


def type_summary(db):
    # Count the forms for each accessioner comment, most common first
    return db.execute("""
        SELECT comment, COUNT(*) AS forms
        FROM determinations
        GROUP BY comment
        ORDER BY forms DESC, comment
    """).fetchall()


def mixed_forms(db):
    # The mixed_forms view in schema.sql finds the forms whose boxes named more than one type.
    # For each one, look up its votes so the reader can see the winning type had the most.
    results = []
    forms = db.execute("SELECT requisition_id, comment FROM mixed_forms ORDER BY requisition_id")
    for requisition_id, comment in forms.fetchall():
        rows = db.execute("SELECT specimen_type, boxes FROM votes WHERE requisition_id = ? "
                          "ORDER BY boxes DESC, specimen_type", (requisition_id,)).fetchall()
        tally = []
        for specimen_type, boxes in rows:
            tally.append(specimen_type + " " + str(boxes))
        results.append((requisition_id, comment, ", ".join(tally)))
    return results


def main():
    # Every stage needs four words: python workflow.py STAGE DATABASE FILE
    if len(sys.argv) != 4 or sys.argv[1] not in ("setup", "check", "report"):
        sys.exit(USAGE)
    stage = sys.argv[1]

    db = sqlite3.connect(sys.argv[2])
    try:
        if stage == "setup":
            setup_database(db, sys.argv[3])
        elif stage == "check":
            count = check_forms(db, sys.argv[3])
            print("Checked", count, "forms using rule version", RULES["version"])
        elif stage == "report":
            path = export_report(db, sys.argv[3])
            print("Specimens in this batch:")
            for comment, forms in type_summary(db):
                print("  ", forms, comment)
            print("Forms that named more than one type (worth a second look):")
            mixed = mixed_forms(db)
            for requisition_id, comment, tally in mixed:
                print("  ", requisition_id, comment, "|", tally)
            if len(mixed) == 0:
                print("   none")
            print("Report saved to", path)
    finally:
        db.close()


if __name__ == "__main__":
    # Show a short message instead of a long traceback for expected problems
    try:
        main()
    except (OSError, ValueError, sqlite3.Error, csv.Error) as error:
        sys.exit("Workflow error: " + str(error))
