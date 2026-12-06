"""Three real clients from the TEST split (row = line number in bank-full.csv,
counted from 0 after the header), used by run.py, the tests, the API demo and
the UI's "Fill example" link. Their true outcome is noted for reference only.
"""

SAMPLE_CLIENTS = (
    # row 11933, did not subscribe; low score
    {"age": 31, "job": "blue-collar", "marital": "single", "education": "unknown",
     "default": "no", "balance": 813, "housing": "yes", "loan": "no",
     "contact": "unknown", "day": 20, "month": "jun", "campaign": 18,
     "pdays": -1, "previous": 0, "poutcome": "unknown"},
    # row 43744, did not subscribe; medium score
    {"age": 27, "job": "unknown", "marital": "single", "education": "tertiary",
     "default": "no", "balance": 6421, "housing": "no", "loan": "no",
     "contact": "cellular", "day": 18, "month": "may", "campaign": 3,
     "pdays": 110, "previous": 4, "poutcome": "failure"},
    # row 44674, subscribed; high score
    {"age": 39, "job": "services", "marital": "single", "education": "secondary",
     "default": "no", "balance": 91, "housing": "no", "loan": "no",
     "contact": "cellular", "day": 3, "month": "sep", "campaign": 1,
     "pdays": 185, "previous": 1, "poutcome": "success"},
)
