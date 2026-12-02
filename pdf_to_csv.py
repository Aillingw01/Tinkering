# ---------------------------------------------------------------------------
# KEYNOTE: pdf_to_csv.py
# An optional helper that turns a filled-in PDF requisition into a CSV row,
# so it can be checked like the rest of the data. It reads the text on the
# page and matches each printed label to its field. If the layout doesn't
# look like the expected form, it stops with a clear error instead of
# guessing, because a wrong guess would put answers in the wrong boxes.
# ---------------------------------------------------------------------------
"""Convert single-page PDF forms to a requisition CSV:
python pdf_to_csv.py OUTPUT.csv FORM1.pdf [FORM2.pdf ...]"""

import csv
import sys

from intake import FORM_LABELS


def parse_form(text):
    # Look up a field by its printed label, ignoring capital letters
    labels = {}
    for field, label in FORM_LABELS.items():
        labels[label.lower()] = field

    # A printed label starts a field. A wrapped line belongs to the same box.
    values = {}
    current = None
    for line in text.split("\n"):
        line = line.strip()
        if line == "":
            continue
        field = None
        colon = line.find(":")
        if colon != -1:
            label = line[:colon]
            field = labels.get(label.strip().lower())
        if field is not None:
            if field in values:
                raise ValueError("repeated label '" + label + "'")
            current = field
            values[field] = line[colon + 1:].strip()
        elif current is not None:
            values[current] = (values[current] + " " + line).strip()

    # An empty box is kept as an empty value. A missing label means we may have read the layout wrong.
    missing = []
    for field, label in FORM_LABELS.items():
        if field not in values:
            missing.append(label)
    if len(missing) > 0:
        raise ValueError("unrecognized layout; missing printed labels: " + ", ".join(missing))
    if values["requisition_id"] == "":
        raise ValueError("a requisition ID is needed to identify the form")
    return values


def convert(paths, output):
    # Only PDF intake needs this package. The checker can run on a CSV by itself.
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise ValueError("Install the PDF dependency with python -m pip install -r requirements-pdf.txt")

    forms = []
    ids = set()
    for path in paths:
        try:
            reader = PdfReader(path)
            if reader.is_encrypted or len(reader.pages) != 1:
                raise ValueError("expected one unencrypted, single-page form per PDF")
            text = reader.pages[0].extract_text()
            if text.strip() == "":
                raise ValueError("no selectable text; transcribe this scan into the CSV")
            form = parse_form(text)
            if form["requisition_id"] in ids:
                raise ValueError("duplicate requisition ID " + form["requisition_id"])
            ids.add(form["requisition_id"])
            forms.append(form)
        except (ValueError, PyPdfError) as error:
            raise ValueError(path + ": " + str(error))

    # Write the CSV only after every form has been read and its ID checked.
    # Mode "x" creates a new file and refuses to overwrite one that already exists.
    with open(output, "x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(FORM_LABELS))
        writer.writeheader()
        for form in forms:
            writer.writerow(form)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Usage: python pdf_to_csv.py OUTPUT.csv FORM1.pdf [FORM2.pdf ...]")
    output = sys.argv[1]
    pdfs = sys.argv[2:]
    try:
        convert(pdfs, output)
        print("Wrote", len(pdfs), "form(s) to", output)
    except (OSError, ValueError) as error:
        sys.exit("PDF conversion error: " + str(error))
