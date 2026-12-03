# ---------------------------------------------------------------------------
# KEYNOTE: show_form.py
# Shows one requisition the way an accessioner reads it: every box on the
# form, split into the boxes the checker ignores (patient and staff details)
# and the eight clinical boxes it reads. Then it shows which words each box
# matched, the votes, and the decision for that one form.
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

        # The boxes the checker does NOT read
        print("Requisition", requisition_id)
        print("Patient and staff boxes (not read by the checker):")
        for field in FORM_LABELS:
            if field not in RULES["type_sources"] and field != "requisition_id":
                print("  " + FORM_LABELS[field] + ": " + form[field])

        # The eight clinical boxes the checker reads
        print("Clinical boxes (read by the checker):")
        for field in RULES["type_sources"]:
            print("  " + FORM_LABELS[field] + ": " + form[field])

        # Decide this one form and show why
        result = determine_type(form, RULES)
        print("Words found in each box:")
        for note in result["evidence"].split(" | ")[1:]:
            print("  " + note)
        print("Votes:", result["votes"])
        print("Decision:", result["comment"])

if not found:
    print(requisition_id, "was not found")
