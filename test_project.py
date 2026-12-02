# ---------------------------------------------------------------------------
# KEYNOTE: test_project.py
# These self-checks show that the project works as described. They start
# with the three example requisitions from the lab (a heart biopsy, a foot
# infection, and a muscle biopsy named only in the procedure comments) and
# use assert to confirm each gets the right comment and priority. Then they
# change one box at a time to test how the decision is made, run the full
# pipeline on the 50 sample forms and on the unseen forms, check the list of
# mixed forms, and confirm a failed run leaves nothing half-saved.
# ---------------------------------------------------------------------------
"""Self-checks for the project. Run from the project folder: python test_project.py"""

import os
import sqlite3

from checker import determine_type
from evaluate import evaluate
from intake import FORM_LABELS
from pdf_to_csv import convert, parse_form
from rules import RULES
from workflow import (REPORT_FIELDS, check_forms, export_report, mixed_forms, read_csv,
                      setup_database, type_summary)

# Files written by the tests go here (the output folder is not saved in git)
TEST_FOLDER = "output/test_files"
os.makedirs(TEST_FOLDER, exist_ok=True)

# Load the sample forms once
FORMS = {}
for row in read_csv("data/requisitions.csv", list(FORM_LABELS)):
    FORMS[row["requisition_id"]] = row

HEART = "Heart Biopsy, Routine Priority, STAT"
MUSCLE = "Muscle Biopsy, STAT priority"
BONE = "Infection in the bone, RUSH priority"
UNCLEAR = "Specimen type unclear, accessioner review"

# A form whose clinical boxes name no specimen type at all
NEUTRAL = {"procedure": "Biopsy", "clinical_history": "Fatigue", "preop_diagnosis": "Mass",
           "description": "Tissue collected.", "tissue_source": "Tissue", "specimen_details": "Fresh.",
           "specimen_labels": "1. Tissue", "comments": ""}


# ----- Helpers ---------------------------------------------------------------

def review(changes, requisition_id):
    # Decide the type of a sample form after changing only the boxes being tested
    record = FORMS[requisition_id].copy()
    record.update(changes)
    return determine_type(record, RULES)


def decide(changes):
    # Decide the specimen type of the neutral form plus the boxes being tested
    record = FORMS["RQ001"].copy()
    record.update(NEUTRAL)
    record.update(changes)
    return determine_type(record, RULES)


def new_database():
    # An in-memory database disappears afterward, so no saved review is touched
    db = sqlite3.connect(":memory:")
    setup_database(db, "schema.sql")
    return db


def count_rows(db, table):
    return db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


def run_review(db, forms="data/requisitions.csv"):
    check_forms(db, forms)
    return export_report(db, TEST_FOLDER + "/review.csv")


def write_file(path, text):
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


def read_file(path):
    with open(path, encoding="utf-8") as file:
        return file.read()


# ----- Specimen type and priority --------------------------------------------

def test_lab_examples_get_the_right_comment():
    # RQ001 is the sample heart requisition, RQ002 is example 1, RQ003 is example 2
    for requisition_id, comment in (("RQ001", HEART), ("RQ002", BONE), ("RQ003", MUSCLE)):
        assert review({}, requisition_id)["comment"] == comment, requisition_id


def test_procedure_comments_are_read():
    # The procedure comments box gets a vote like any other clinical box
    assert decide({"comments": "Muscle biopsy"})["votes"] == {"muscle biopsy": 1}


def test_infection_words_point_to_bone():
    for diagnosis in ("Osteomyelitis", "Necrotizing fasciitis", "Gangrene of toe", "Abscess"):
        assert decide({"preop_diagnosis": diagnosis})["votes"] == {"bone infection": 1}, diagnosis
    assert decide({"specimen_labels": "1. Clean margin | 2. Dirty margin"})["votes"] == {"bone infection": 1}


def test_most_boxes_wins():
    # One heart word in the history does not outvote two boxes that point to bone
    determination = decide({"clinical_history": "Diabetes, heart failure",
                            "preop_diagnosis": "Osteomyelitis", "tissue_source": "Left foot, 2nd toe"})
    assert determination["comment"] == BONE
    assert determination["votes"] == {"bone infection": 2, "heart biopsy": 1}
    assert "Clinical history: heart" in determination["evidence"]


def test_tie_or_no_type_words_is_unclear():
    determination = decide({})
    assert determination["comment"] == UNCLEAR
    assert determination["evidence"] == "No specimen type words found."
    tie = decide({"clinical_history": "Heart failure, cardiomyopathy", "description": "Heart tissue.",
                  "preop_diagnosis": "Myositis", "tissue_source": "Muscle, left deltoid"})
    assert tie["votes"] == {"heart biopsy": 2, "muscle biopsy": 2}
    assert tie["comment"] == UNCLEAR


def test_one_box_is_not_enough():
    # Like unseen form RQ102: the only words recognized are an old toe amputation in the history
    one_box = decide({"clinical_history": "OHT 2021, prior toe amputation"})
    assert one_box["votes"] == {"bone infection": 1}
    assert one_box["comment"] == UNCLEAR
    # A second box that names the same type is enough to decide
    two_boxes = decide({"clinical_history": "Prior toe amputation", "preop_diagnosis": "Osteomyelitis"})
    assert two_boxes["comment"] == BONE


def test_whole_words_only():
    # "cardiomyopathy" is a heart word; it does not also count as the muscle word "myopathy"
    assert decide({"preop_diagnosis": "Cardiomyopathy"})["votes"] == {"heart biopsy": 1}
    assert decide({"tissue_source": "Hearth"})["votes"] == {}
    # Capitals and punctuation don't matter, so "LEFT-DELTOID" reads as "left deltoid"
    assert decide({"tissue_source": "LEFT-DELTOID"})["votes"] == {"muscle biopsy": 1}


def test_patient_boxes_are_not_read():
    # Only the clinical boxes decide the type, so the patient boxes can say anything
    changes = {"patient_id": "", "patient_name": "Heart", "dob": "", "surgeon": "Cardiac surgery"}
    assert review(changes, "RQ002")["comment"] == BONE


# ----- The whole pipeline ----------------------------------------------------

def test_rerun_starts_clean_and_matches_key():
    # Run the whole review twice; the second run must replace the first, not add to it
    db = new_database()
    for attempt in (1, 2):
        if attempt == 2:
            setup_database(db, "schema.sql")
        report = run_review(db)
        wrong, totals, correct = evaluate(report, "data/answer_key.csv")
        assert wrong == []
        assert totals == correct == {"heart biopsy": 17, "muscle biopsy": 17, "bone infection": 16}
        assert count_rows(db, "requisitions") == 50
        assert count_rows(db, "determinations") == 50
        # One vote row per type named: 50 forms, 7 of which also named a second type
        assert count_rows(db, "votes") == 57
    assert len(read_csv(report, REPORT_FIELDS)) == 50
    comment = db.execute("SELECT comment FROM determinations WHERE requisition_id = 'RQ003'")
    assert comment.fetchone()[0] == MUSCLE


def test_batch_summary_counts_each_type():
    db = new_database()
    run_review(db)
    assert type_summary(db) == [(HEART, 17), (MUSCLE, 17), (BONE, 16)]


def test_mixed_forms_are_listed_with_their_votes():
    # The SQL view finds every form whose boxes named more than one type
    db = new_database()
    run_review(db)
    mixed = mixed_forms(db)
    ids = []
    for requisition_id, comment, tally in mixed:
        ids.append(requisition_id)
    assert ids == ["RQ006", "RQ018", "RQ027", "RQ028", "RQ035", "RQ040", "RQ044"]
    # RQ006: a heart-transplant patient with a toe infection
    assert mixed[0] == ("RQ006", BONE, "bone infection 6, heart biopsy 1")


def test_unseen_forms_show_the_limits():
    # These forms use shorthand such as EMB, RV, and OM. The word lists were not tuned to them.
    report = run_review(new_database(), "data/unseen_requisitions.csv")
    wrong, totals, correct = evaluate(report, "data/unseen_answer_key.csv")
    assert totals == {"heart biopsy": 4, "muscle biopsy": 4, "bone infection": 4}
    assert wrong == [("RQ102", "heart biopsy", "unclear"),
                     ("RQ105", "muscle biopsy", "unclear"),
                     ("RQ109", "bone infection", "unclear"),
                     ("RQ111", "heart biopsy", "unclear")]
    # Every miss goes to the accessioner; no form gets the wrong priority
    for record_id, expected_type, reported_type in wrong:
        assert reported_type == "unclear", record_id


def test_repeated_form_rolls_back_everything():
    # The second copy of RQ001 fails after RQ001 and RQ002 were already saved
    db = new_database()
    forms = TEST_FOLDER + "/repeated_form.csv"
    lines = read_file("data/requisitions.csv").splitlines()
    write_file(forms, "\n".join([lines[0], lines[1], lines[2], lines[1]]) + "\n")
    try:
        check_forms(db, forms)
        assert False, "expected an error"
    except sqlite3.IntegrityError:
        pass
    for table in ("requisitions", "determinations", "votes"):
        assert count_rows(db, table) == 0, table


def test_grading_reports_a_wrong_type():
    report = run_review(new_database())
    key = TEST_FOLDER + "/modified_key.csv"
    write_file(key, read_file("data/answer_key.csv").replace("RQ001,heart biopsy", "RQ001,muscle biopsy"))
    wrong, totals, correct = evaluate(report, key)
    assert wrong == [("RQ001", "muscle biopsy", "heart biopsy")]
    assert (totals["muscle biopsy"], correct["muscle biopsy"]) == (18, 17)


def test_grader_rejects_repeated_or_broken_rows():
    report = run_review(new_database())
    key = TEST_FOLDER + "/bad_key.csv"
    original = read_file("data/answer_key.csv")
    for row, message in (("RQ001,heart biopsy", "more than once"),
                         ("RQ051", "column count")):
        write_file(key, original + row + "\n")
        try:
            evaluate(report, key)
            assert False, "expected an error for " + row
        except ValueError as error:
            assert message in str(error), row


# ----- PDF intake ------------------------------------------------------------

def test_pdf_reader_needs_every_printed_label():
    lines = []
    for label in FORM_LABELS.values():
        lines.append(label + ":")
    text = "\n".join(lines).replace("Requisition ID:", "Requisition ID: A1")
    assert parse_form(text)["requisition_id"] == "A1"
    for broken, message in ((text.replace("Date of birth:", ""), "missing printed labels"),
                            (text + "\nPatient ID: P100", "repeated label")):
        try:
            parse_form(broken)
            assert False, "expected an error"
        except ValueError as error:
            assert message in str(error)


def test_pdf_matches_csv_in_every_field():
    try:
        import pypdf  # noqa: F401
    except ImportError:
        print("skipped: the PDF test needs the optional pypdf package")
        return
    target = TEST_FOLDER + "/converted.csv"
    if os.path.exists(target):
        os.remove(target)
    convert(["examples/requisition.pdf"], target)
    assert read_csv(target, list(FORM_LABELS)) == [FORMS["RQ003"]]


if __name__ == "__main__":
    tests = [
        test_lab_examples_get_the_right_comment,
        test_procedure_comments_are_read,
        test_infection_words_point_to_bone,
        test_most_boxes_wins,
        test_tie_or_no_type_words_is_unclear,
        test_one_box_is_not_enough,
        test_whole_words_only,
        test_patient_boxes_are_not_read,
        test_rerun_starts_clean_and_matches_key,
        test_batch_summary_counts_each_type,
        test_mixed_forms_are_listed_with_their_votes,
        test_unseen_forms_show_the_limits,
        test_repeated_form_rolls_back_everything,
        test_grading_reports_a_wrong_type,
        test_grader_rejects_repeated_or_broken_rows,
        test_pdf_reader_needs_every_printed_label,
        test_pdf_matches_csv_in_every_field,
    ]
    for test in tests:
        test()
        print("passed:", test.__name__)
    print("All", len(tests), "checks passed")
