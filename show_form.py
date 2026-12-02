# ---------------------------------------------------------------------------
# KEYNOTE: show_form.py
# Shows one requisition the way an accessioner reads it: the eight clinical
# boxes the checker reads, then the votes and the decision for that one form.
# It looks in both the main forms and the unseen forms.
# ---------------------------------------------------------------------------
"""Show one requisition and its decision: python show_form.py RQ006"""

import sys

from checker import determine_type
from intake import FORM_LABELS
from rules import RULES
from workflow import read_csv

if len(sys.argv) != 2:
    sys.exit("Usage: python show_form.py REQUISITION_ID")
requisition_id = sys.argv[1]

# Load both sets of forms into one list
forms = read_csv("data/requisitions.csv", list(FORM_LABELS))
forms = forms + read_csv("data/unseen_requisitions.csv", list(FORM_LABELS))

found = False
for form in forms:
    if form["requisition_id"] == requisition_id:
        found = True

        # Print the boxes the checker reads, one per line
        print(requisition_id)
        for field in RULES["type_sources"]:
            print("  " + FORM_LABELS[field] + ": " + form[field])

        # Decide this one form and show the result
        result = determine_type(form, RULES)
        print("Votes:", result["votes"])
        print("Decision:", result["comment"])

if not found:
    print(requisition_id, "was not found")
