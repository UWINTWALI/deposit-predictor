"""Project-wide constants: paths, feature order, allowed levels and value ranges.

Every other module imports from here, so a change (for example a new file
location) is made in one place only.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "bank-full.csv"
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODELS_DIR / "final_model.pkl"
METADATA_PATH = MODELS_DIR / "model_metadata.json"
REPORT_PATH = MODELS_DIR / "model_report.json"      # numbers for the metrics page

# ---------------------------------------------------------------- settings
RANDOM_STATE = 42
TEST_SIZE = 0.20
TARGET = "y"
RAW_DELIMITER = ";"          # the UCI file uses semicolons, not commas

# Header of bank-full.csv, in file order. A tuple: the order is fixed and
# must never be changed by accident.
RAW_HEADER = ("age", "job", "marital", "education", "default", "balance",
              "housing", "loan", "contact", "day", "month", "duration",
              "campaign", "pdays", "previous", "poutcome", "y")

# Columns that exist in the file but must never reach the model.
# duration = length of the call, only known AFTER the call -> target leakage.
LEAKY_COLUMNS = frozenset({"duration"})

# The 15 model inputs in the exact order the saved pipeline was fitted with
# (sklearn checks this order at predict time). A tuple, so it cannot drift.
FEATURES = tuple(c for c in RAW_HEADER if c not in LEAKY_COLUMNS and c != TARGET)

NUMERIC_FEATURES = ("age", "balance", "day", "campaign", "pdays", "previous")
CATEGORICAL_FEATURES = tuple(c for c in FEATURES if c not in NUMERIC_FEATURES)

# Allowed category levels, exactly as they appear in bank-full.csv.
# frozenset: O(1) membership test for every incoming value, and immutable,
# so no code can add a level the model has never seen.
LEVELS = {
    "job": frozenset({"admin.", "blue-collar", "entrepreneur", "housemaid",
                      "management", "retired", "self-employed", "services",
                      "student", "technician", "unemployed", "unknown"}),
    "marital": frozenset({"divorced", "married", "single"}),
    "education": frozenset({"primary", "secondary", "tertiary", "unknown"}),
    "default": frozenset({"no", "yes"}),
    "housing": frozenset({"no", "yes"}),
    "loan": frozenset({"no", "yes"}),
    "contact": frozenset({"cellular", "telephone", "unknown"}),
    "month": frozenset({"jan", "feb", "mar", "apr", "may", "jun",
                        "jul", "aug", "sep", "oct", "nov", "dec"}),
    "poutcome": frozenset({"failure", "other", "success", "unknown"}),
}

# Numeric ranges = min and max seen in bank-full.csv (checked on 6 Dec 2026;
# the training split has the same min and max). Values outside are rejected
# because the model has never seen them and its output there is not trustworthy.
NUMERIC_RANGES = {
    "age": (18, 95),
    "balance": (-8019, 102127),
    "day": (1, 31),
    "campaign": (1, 63),          # includes the current call, so at least 1
    "previous": (0, 275),
    "pdays": (1, 871),            # plus the special code -1, see below
}
# pdays = -1 is a code meaning "never contacted before"; 0 never occurs.
PDAYS_NEVER = -1
