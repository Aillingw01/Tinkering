-- ---------------------------------------------------------------------------
-- KEYNOTE: schema.sql
-- This file builds the SQLite database that stores one batch of accessioning.
-- It has three tables: the submitted forms, the checker's decision for each
-- form (the specimen type and the comment with its priority), and the votes
-- behind each decision. Two views read them. "report" puts each decision next
-- to the procedure and tissue site it came from, for export. "mixed_forms"
-- finds the forms whose boxes pointed to more than one type, so a person can
-- give them a second look. The script starts by removing the old tables, so
-- every run starts clean and the script can run again.
-- ---------------------------------------------------------------------------

--Remove the old views and tables so the script can run again
DROP VIEW IF EXISTS mixed_forms;
DROP VIEW IF EXISTS report;
DROP TABLE IF EXISTS votes;
DROP TABLE IF EXISTS determinations;
DROP TABLE IF EXISTS requisitions;

--One row per submitted form, exactly as it was filled in.
--There is no priority column: the accessioner decides the priority.
CREATE TABLE requisitions (
    requisition_id TEXT PRIMARY KEY,
    patient_id TEXT,
    patient_name TEXT,
    dob TEXT,
    circulating_nurses TEXT,
    procedure TEXT,
    procedure_datetime TEXT,
    clinical_history TEXT,
    preop_diagnosis TEXT,
    description TEXT,
    tissue_source TEXT,
    surgeon TEXT,
    specimen_count TEXT,
    specimen_details TEXT,
    specimen_labels TEXT,
    comments TEXT
);

--The checker's decision for each form: the specimen type, the comment
--(with priority) that the accessioner returns, and the words that decided it
CREATE TABLE determinations (
    requisition_id TEXT PRIMARY KEY,
    specimen_type TEXT,
    comment TEXT,
    evidence TEXT
);

--How many boxes on each form pointed to each specimen type.
--A type that no box named gets no row.
CREATE TABLE votes (
    requisition_id TEXT,
    specimen_type TEXT,
    boxes INTEGER
);

--Create a view named report combining each form with its decision
CREATE VIEW report AS

--Select the form ID, what the form says was done, and the decision
SELECT r.requisition_id, r.procedure, r.tissue_source,
       d.specimen_type, d.comment, d.evidence

--Use r and d as short names for the two tables
FROM requisitions AS r

--Match each form to its decision
JOIN determinations AS d ON r.requisition_id = d.requisition_id

--List the forms in order
ORDER BY r.requisition_id;

--Create a view named mixed_forms listing the forms whose boxes named more than one type
CREATE VIEW mixed_forms AS

--Select the form ID, its decision, and how many different types got votes
SELECT v.requisition_id, d.comment, COUNT(*) AS types_named

--Use v and d as short names for the two tables
FROM votes AS v

--Match each vote to the decision for the same form
JOIN determinations AS d ON v.requisition_id = d.requisition_id

--Make one group per form, and keep only the forms where more than one type got a vote
GROUP BY v.requisition_id, d.comment
HAVING COUNT(*) > 1;
