# ---------------------------------------------------------------------------
# KEYNOTE: checker.py
# This is the heart of the project. It reads one biopsy requisition the way
# an accessioner would and decides what kind of specimen arrived: an
# infection in the bone, a muscle biopsy, or a heart biopsy. Each clinical
# box on the form votes for the types its words point to, and the type named
# in the most boxes wins. The checker returns that type's comment with its
# priority, such as "Muscle Biopsy, STAT priority". When the form gives too
# little to go on, it asks the accessioner to look instead of guessing. It also returns the vote
# count for each type and which words it found in which box, so a person can
# see why it decided.
# ---------------------------------------------------------------------------
"""Decide the specimen type of one form. No database or file access is needed here."""

from intake import FORM_LABELS

# These marks are treated like spaces when the checker reads the words in a box
PUNCTUATION = ".,;:!?()[]{}<>/\\|-_\"'*#&+=~@$%^“”‘’–—"


def words_of(text):
    # Lowercase the text, turn punctuation into spaces, and split it into a list of words
    text = text.lower()
    for mark in PUNCTUATION:
        text = text.replace(mark, " ")
    return text.split()


def contains_term(text, term):
    # Pad both with spaces so "heart" matches "heart biopsy" but not "hearth"
    padded_text = " " + " ".join(words_of(text)) + " "
    padded_term = " " + " ".join(words_of(term)) + " "
    return padded_term in padded_text


def matching_words(text, words):
    # List the words from the list that appear in the text
    found = []
    for word in words:
        if contains_term(text, word):
            found.append(word)
    return found


def determine_type(record, rules):
    # Count how many boxes point to each specimen type.
    # A box can vote for more than one type, but only once for each type.
    votes = {}
    notes = []
    for field in rules["type_sources"]:
        found_here = []
        for specimen_type, words in rules["type_words"].items():
            found = matching_words(record[field], words)
            if len(found) > 0:
                votes[specimen_type] = votes.get(specimen_type, 0) + 1
                found_here.extend(found)
        if len(found_here) > 0:
            notes.append(FORM_LABELS[field] + ": " + ", ".join(found_here))

    # No type words anywhere: the accessioner has to look at the specimen
    if len(votes) == 0:
        return {"specimen_type": "unclear",
                "comment": rules["type_comments"]["unclear"],
                "votes": votes,
                "evidence": "No specimen type words found."}

    # The type named in the most boxes wins, if enough boxes name it.
    # A tie for first place, or a winner named in too few boxes, goes to the accessioner.
    most = max(votes.values())
    leaders = []
    for specimen_type, count in votes.items():
        if count == most:
            leaders.append(specimen_type)
    if len(leaders) == 1 and most >= rules["min_boxes"]:
        winner = leaders[0]
    else:
        winner = "unclear"

    # Show the vote count and which words were found in which box
    tally = []
    for specimen_type, count in votes.items():
        tally.append(specimen_type + " " + str(count))
    evidence = " | ".join(["Votes: " + ", ".join(tally)] + notes)
    return {"specimen_type": winner, "comment": rules["type_comments"][winner],
            "votes": votes, "evidence": evidence}
