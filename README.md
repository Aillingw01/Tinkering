# Biopsy requisition accessioning

This introductory bioinformatics project reads biopsy requisitions the way an accessioner does. For each form it decides what kind of specimen arrived and returns the accessioner's comment with its priority:

| Specimen type | Comment returned |
| --- | --- |
| Infection in the bone (foot, toe, or bone removal) | Infection in the bone, RUSH priority |
| Muscle biopsy | Muscle Biopsy, STAT priority |
| Heart biopsy | Heart Biopsy, Routine Priority, STAT |

Priority is not a box on the requisition. The accessioner decides it from the specimen type, and so does the checker.

The main dataset holds 50 fictional, fully completed requisitions in mixed arrival order, the way they reach a real accessioning bench: 17 heart biopsies, 17 muscle biopsies, and 16 foot, toe, or bone removals for infection. Seven of them are mixed forms, where one or two boxes mention a different type, as real histories often do. A second set of 12 **unseen** forms is written in the shorthand real requisitions use (EMB, RV, CK, OM) and tests the rules on wording they were not built around. Procedure times are in military time (`2025-10-01 1330`).

## Run the sample

Open this folder in VS Code. Use a Bash terminal (Git Bash on Windows) and Python 3.9 or newer. The CSV workflow uses only the Python standard library, and the commands below are run from the project folder.

```bash
bash run_project.sh
```

The script prints how many specimens of each type arrived, lists the mixed forms with their votes, and says where the report was saved:

```
Specimens in this batch:
   17 Heart Biopsy, Routine Priority, STAT
   17 Muscle Biopsy, STAT priority
   16 Infection in the bone, RUSH priority
Forms that named more than one type (worth a second look):
   RQ006 Infection in the bone, RUSH priority | bone infection 6, heart biopsy 1
   RQ018 Infection in the bone, RUSH priority | bone infection 5, heart biopsy 2
   ...
```

Each run rebuilds `output/review.sqlite3` and replaces `output/review.csv`, so copy a report elsewhere if you want to keep it. The report has one row per form: the procedure and tissue site/source, the specimen type, the accessioner comment, and in `type_evidence` the words that led to the decision.

To choose the input file and an output directory, pass them in this order. Relative paths are resolved from the current terminal directory.

```bash
bash run_project.sh data/requisitions.csv output
```

Set the `PYTHON` environment variable to select a particular interpreter. For example, in a Bash terminal with an active virtual environment, run `PYTHON=python bash run_project.sh`.

On the Windows computer used for this project, the same sample also runs from PowerShell using the installed project tools. Open PowerShell in this folder and run these three lines.

```powershell
$projectTools = "$env:LOCALAPPDATA\RequisitionProjectTools"
$env:PYTHON = "$projectTools\cpython\tools\python.exe"
& "$projectTools\git\usr\bin\sh.exe" -lc 'sh ./run_project.sh'
```

## Follow one record

Open [the PDF form](examples/requisition.pdf) for **RQ003**. The procedure is a needle biopsy and the tissue site/source reads `Tissue, left thigh mass`. The word "muscle" appears only in the procedure comments at the bottom of the form. The checker reads the whole form and counts the boxes that point to each type. The clinical history names the quadriceps, the pre-op diagnosis names myositis, the description, tissue site/source, and specimen labels name the thigh, and the procedure comments name muscle. That is six boxes for a muscle biopsy and none for any other type, so it returns `Muscle Biopsy, STAT priority`. See [the extracted fields](examples/extracted_requisition.csv) and [the full example report](examples/review.csv).

Now compare a mixed form. **RQ006** is a toe amputation for osteomyelitis in a patient whose clinical history reads `Heart transplant in 2020, diabetes`. The history box votes for a heart biopsy, but the procedure, pre-op diagnosis, description, tissue site/source, specimen labels, and procedure comments all point to an infection in the bone. Bone wins 6 votes to 1 and the form returns `Infection in the bone, RUSH priority`. A simple search for "heart" would have gotten this form wrong.

1. [run_project.sh](run_project.sh) chooses the input file, prepares the output directory, removes the previous report, and runs the three stages of `workflow.py`: setup, check, and report. It stops at the first stage that fails.
2. [workflow.py](workflow.py) reads the submitted forms and stops if the header or a row's column count is wrong. It saves each form, passes it to the checker, and stores the decision and its votes. Everything is saved in one transaction, so a failure partway through (such as the same requisition ID appearing twice) saves nothing.
3. [determine_type](checker.py) reads the clinical boxes, counts the votes for each specimen type, and returns the winning type, its comment, the vote counts, and the words it found. For RQ003, the decision is a muscle biopsy.
4. [schema.sql](schema.sql) first drops the old tables so the script can run again. It then defines three tables and two views:
   - `requisitions` keeps the submitted forms.
   - `determinations` holds each form's specimen type, comment, and evidence.
   - `votes` holds how many boxes pointed to each type, one row per type named.
   - The `report` view uses a `JOIN` to put each decision next to the procedure and tissue site/source it came from.
   - The `mixed_forms` view uses `GROUP BY` and `HAVING COUNT(*) > 1` to find the forms where more than one type got votes.

   The batch summary is a `GROUP BY` query that counts the forms for each comment.

## How the type is decided

Eight boxes are read: procedure, clinical history, pre-op diagnosis, description, tissue site/source, specimen details, specimen labels, and procedure comments. The patient, nurse, surgeon, date/time, and count boxes are kept with the form but don't affect the decision. Each box votes once for every type whose words it contains, using the word lists in [rules.py](rules.py):

| Specimen type | Example words |
| --- | --- |
| Infection in the bone | osteomyelitis, necrotizing fasciitis, abscess, gangrene, clean margin, dirty margin, toe, foot, heel, amputation |
| Muscle biopsy | muscle, myositis, myopathy, muscular dystrophy, quadriceps, deltoid, biceps, thigh |
| Heart biopsy | heart, cardiac, endomyocardial, ventricle, cardiomyopathy, myocarditis, arrhythmia |

The type named in the most boxes wins, so a single stray word, such as "heart failure" in the history of a foot infection, does not change the answer. The winner must also be named in **at least two boxes**. One box alone is too little to set a priority on.

As a safety net, three kinds of form return `Specimen type unclear, accessioner review` instead of a guess:
- a form that names no type;
- a form that names two types in the same number of boxes;
- a form whose leading type appears in only one box.

None of the main 50 forms needs the safety net; four of the unseen forms do. The accessioner, who can see the specimen, makes the final call.

Words are matched whole (“heart” does not match “hearth”, and “cardiomyopathy” does not count as the muscle word “myopathy”). Capitals don't matter and punctuation counts as a space, so “LEFT-DELTOID” reads as “left deltoid.” These are classroom rules for a limited vocabulary. Abbreviations such as RV, EMB, or I&D are not recognized. Every foot, toe, or bone removal in the word lists is treated as an infection in the bone. Version 3.1 of the rules decides the specimen type and priority only.

## Read a PDF into CSV

The optional converter accepts one selectable-text PDF per requisition. Use Python **3.10+** for the PDF dependency. From the project directory run the following commands with the same interpreter.

```bash
python -m pip install -r requirements-pdf.txt
mkdir -p output
python pdf_to_csv.py output/from_pdf.csv examples/requisition.pdf
bash run_project.sh output/from_pdf.csv output/pdf_review
```

Open the extracted CSV to inspect the transcription. The output CSV comes first; you can list several PDF paths after it to produce a combined CSV. The converter never overwrites an existing file, so choose a new CSV filename for each conversion.

The supported form has one page, one column, and the printed labels listed in [intake.py](intake.py). Each label starts a line and ends in a colon. Text on the following lines belongs to the preceding label. Missing or repeated printed labels stop conversion. Image-only scans require transcription. When the actual intake form is available, check its text order and labels against the fictional example before using this importer.

## Evaluate the results

[The answer key](data/answer_key.csv) lists the expected specimen type for every requisition. It is used only for evaluation. The checker never loads it.

```bash
python evaluate.py examples/review.csv data/answer_key.csv
python test_project.py
```

To grade your own run, use `output/review.csv` (or the report path printed by Bash). Evaluation prints the overall score, the score for each specimen type, and every form where the report and key disagree. On the main 50 forms, the result is **50 of 50**. That number is expected rather than impressive: the main forms and the word lists were written with the same vocabulary. The unseen forms are the real test.

## Test on unseen forms

[The unseen forms](data/unseen_requisitions.csv) are 12 requisitions (4 of each type) written in the shorthand found on real forms, with [their own answer key](data/unseen_answer_key.csv). The word lists were not changed to fit them.

```bash
bash run_project.sh data/unseen_requisitions.csv output/unseen
python evaluate.py output/unseen/review.csv data/unseen_answer_key.csv
```

The result is **8 of 12** correct, and **no form gets the wrong priority**: all four misses go to accessioner review. They show the limits of a word list:

| Form | Expected | Returned | Why |
| --- | --- | --- | --- |
| RQ102 | heart biopsy | unclear | The form says only `EMB` and `RV`, which the rules don't know. The one recognized phrase is an old `toe amputation` in the history: one box, too few to decide. |
| RQ105 | muscle biopsy | unclear | `IBM` and `R VL` are abbreviations, so no box names a type. |
| RQ109 | bone infection | unclear | `OM calcaneus` and `DFU` are abbreviations, so no box names a type. |
| RQ111 | heart biopsy | unclear | Only the clinical history (`Cardiac sarcoid, heart block`) names a type; `RV` elsewhere is not recognized. One box, too few to decide. |

Adding abbreviations to the word lists would fix these four, but the fix should be checked on new forms that were not used to choose the words.

[test_project.py](test_project.py) uses `assert` to check:
- the three example requisitions from the lab;
- each part of the decision on small altered forms;
- the full pipeline on both sets of forms, and the list of mixed forms;
- a run that fails partway through;
- the grader.

It prints one line per passed check and writes its scratch files to `output/test_files/`. The PDF round-trip check runs when the optional dependency is installed.

## Problems found while building the checker

Each rule in the checker answers a specific problem with reading requisitions.

1. **A word inside a longer word.** A plain text search for "myopathy" also finds it inside "cardiomyopathy", which would give heart forms muscle votes. The checker matches whole words only.
2. **One stray word.** A heart-transplant patient with a toe infection (RQ006) mentions "heart" in the history. Counting votes box by box, with the most boxes winning, keeps one mention from changing the answer.
3. **A perfect score that proved little.** The first 50 forms and the word lists used the same vocabulary, so 50 of 50 was expected. The unseen forms, written in real shorthand, give an honest measure.
4. **A confident wrong answer.** In the first version, RQ102 (a heart biopsy written as `EMB` and `RV`) was labeled `Infection in the bone, RUSH priority` because of one old toe amputation in the history. An accessioner would catch it on seeing the specimen, but the checker gave no warning. Requiring at least two boxes sends it to review instead. The cost is that RQ111, a heart biopsy also named in only one box, now goes to review too. A form to double-check is safer than a wrong priority.
5. **Still open: abbreviations.** Requisitions are full of shorthand (EMB, RV, OM, DFU, IBM) that the word lists don't contain.

## Change a criterion

Start with a pair of example requisitions and write down what the accessioner should return for each. For a new specimen word, include a form that should match it and a similar form that should not. Edit the word lists or comments in [rules.py](rules.py), update the test, and bump the rule version. Update the answer key only when the expected decision changes. Rerun Bash and compare the new report with the key, then run the unseen forms again to see whether the change helps on wording it was not written for.
