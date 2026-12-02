# ---------------------------------------------------------------------------
# KEYNOTE: intake.py
# This file is the project's map of the requisition form. It lists every box
# on the form, pairing the short column name used in the CSV and database with
# the label printed on the paper form. There is no priority box: the
# accessioner decides the priority from the specimen type. The other Python
# files read this one list, so they all agree on what each field is called
# and in what order it appears.
# ---------------------------------------------------------------------------
"""Column names shared by the CSV importer, the database, and the checker."""

# Each entry pairs the CSV column on the left with the label printed on the form.
FORM_LABELS = {
    "requisition_id": "Requisition ID",
    "patient_id": "Patient ID",
    "patient_name": "Patient name",
    "dob": "Date of birth",
    "circulating_nurses": "Circulating nurses",
    "procedure": "Procedure",
    "procedure_datetime": "Procedure date/time",
    "clinical_history": "Clinical history",
    "preop_diagnosis": "Pre-op diagnosis",
    "description": "Description",
    "tissue_source": "Tissue site/source",
    "surgeon": "Surgeon",
    "specimen_count": "Number of specimens",
    "specimen_details": "Specimen details",
    "specimen_labels": "Specimen labels",
    "comments": "Procedure comments",
}
