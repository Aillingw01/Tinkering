# ---------------------------------------------------------------------------
# KEYNOTE: evaluate.py
# This file grades the checker. It compares the specimen type in a review
# report with an answer key that was written separately, one row per form.
# It prints the overall score, the score for each specimen type, and every
# form where the two disagree. Running it on the unseen forms, which use
# wording the word lists were not built around, shows how the rules would do
# on real requisitions. The checker never sees the key.
# ---------------------------------------------------------------------------
"""Compare a review report with an answer key: python evaluate.py REPORT.csv KEY.csv"""

import csv
import sys


def load_types(path):
    # Return {requisition ID: specimen type} from a report or an answer key
    types = {}
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)

        # Check the columns before reading any rows
        header = reader.fieldnames
        if header is None or "requisition_id" not in header or "specimen_type" not in header:
            raise ValueError(path + ": needs requisition_id and specimen_type columns")

        # Each form gets exactly one row
        for row in reader:
            where = path + ", line " + str(reader.line_num)
            if None in row or None in row.values():
                raise ValueError(where + ": unexpected column count")
            record_id = row["requisition_id"]
            if record_id in types:
                raise ValueError(where + ": " + record_id + " appears more than once")
            types[record_id] = row["specimen_type"]
    return types


def evaluate(report, key):
    reported = load_types(report)
    expected = load_types(key)
    if len(expected) == 0 or set(reported) != set(expected):
        raise ValueError("Report and key must cover the same nonempty set of requisition IDs.")

    # Count the forms and the correct answers for each expected type,
    # and list each form whose specimen type differs from the key
    totals = {}
    correct = {}
    wrong = []
    for record_id in sorted(expected):
        specimen_type = expected[record_id]
        totals[specimen_type] = totals.get(specimen_type, 0) + 1
        if reported[record_id] == specimen_type:
            correct[specimen_type] = correct.get(specimen_type, 0) + 1
        else:
            wrong.append((record_id, specimen_type, reported[record_id]))
    return wrong, totals, correct


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python evaluate.py REPORT.csv KEY.csv")
    try:
        wrong, totals, correct = evaluate(sys.argv[1], sys.argv[2])
    except (ValueError, OSError, csv.Error) as error:
        sys.exit("Evaluation error: " + str(error))

    total = sum(totals.values())
    print("Specimen types correct:", total - len(wrong), "of", total)
    for specimen_type in sorted(totals):
        print("  ", specimen_type + ":", correct.get(specimen_type, 0), "of", totals[specimen_type])
    for record_id, expected_type, reported_type in wrong:
        print("Wrong type: " + record_id + ", expected " + expected_type + ", got " + reported_type)
