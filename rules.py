# ---------------------------------------------------------------------------
# KEYNOTE: rules.py
# This file holds the accessioning decisions the checker follows: which boxes
# on the form are read, which words point to each of the three specimen types
# (bone infection, muscle biopsy, heart biopsy), and the comment and priority
# the accessioner returns for each type. Because these lists are kept apart
# from the logic in checker.py, a word or a comment can be changed without
# rewriting code. The rule version is printed with every run, so each result
# can be traced back to the rules that produced it.
# ---------------------------------------------------------------------------
"""Accessioning criteria. Bump the version when changing a decision."""

RULES = {
    "version": "3.1",

    # The winning type must be named in at least this many boxes. One box alone,
    # such as an old "toe amputation" in the history, is too little to decide on.
    "min_boxes": 2,

    # The boxes read when deciding the specimen type (the whole clinical part of the form)
    "type_sources": ("procedure", "clinical_history", "preop_diagnosis", "description",
                     "tissue_source", "specimen_details", "specimen_labels", "comments"),

    # Words that point to each specimen type. A box that contains any of a
    # type's words gives that type one vote.
    "type_words": {
        "bone infection": ("osteomyelitis", "necrotizing fasciitis", "fasciitis", "infection",
                           "infected", "abscess", "gangrene", "cellulitis", "septic", "ulcer",
                           "foot", "toe", "toes", "toenail", "heel", "metatarsal", "bone",
                           "amputation", "debridement", "clean margin", "dirty margin"),
        "muscle biopsy": ("muscle", "muscles", "skeletal muscle", "myositis", "dermatomyositis",
                          "polymyositis", "myopathy", "muscular dystrophy", "rhabdomyolysis",
                          "quadriceps", "deltoid", "biceps", "vastus lateralis", "thigh",
                          "creatine kinase"),
        "heart biopsy": ("heart", "cardiac", "endomyocardial", "myocardium", "myocardial",
                         "myocarditis", "cardiomyopathy", "ventricle", "ventricular",
                         "arrhythmia", "atrial fibrillation", "ejection fraction"),
    },

    # What the accessioner returns for each specimen type. "unclear" is the
    # safety net for a form that names no type, names two types equally, or
    # names its leading type in too few boxes.
    "type_comments": {
        "bone infection": "Infection in the bone, RUSH priority",
        "muscle biopsy": "Muscle Biopsy, STAT priority",
        "heart biopsy": "Heart Biopsy, Routine Priority, STAT",
        "unclear": "Specimen type unclear, accessioner review",
    },
}
