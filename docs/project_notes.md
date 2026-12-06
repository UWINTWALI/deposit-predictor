# Project notes

Design details and the course requirement checklist. Paths starting with `../` refer to the analysis project this app came from.

## Modules

| Module | Class / function | Responsibility |
|---|---|---|
| `src/config.py` | constants | Paths, the 15 features in model order (tuple), allowed levels (frozensets), value ranges |
| `src/data_loader.py` | `DataLoader`, `DataValidationError` | Read the raw CSV with the `csv` module, check header and types, count levels (`Counter`), log bad rows |
| `src/validator.py` | `FieldRule` → `NumericRule`, `CategoricalRule`, `ForbiddenRule`; `RecordValidator` | Business rules for one client; every rule has the same `check()` (polymorphism); all errors reported together |
| `src/preprocessing.py` | `build_preprocessor()`, `make_pipeline()` | The ColumnTransformer from the notebook (15 → 51 columns) |
| `src/models.py` | `ModelTrainer` | Candidates, CV search, threshold from out-of-fold scores, final fit, safe save |
| `src/evaluation.py` | `Evaluator` | Accuracy, precision, recall, F1, ROC-AUC, PR-AUC, confusion matrix, gain |
| `src/predictor.py` | `Predictor`, `InvalidRecordError` | Load the model once, validate, score, add decision and risk band |
| `src/pipeline.py` | `AnalyticsPipeline` | Composition of all the above for `run.py` |
| `app/main.py` | FastAPI app | Loads `Predictor` once in `lifespan`, defines the endpoints |
| `app/schemas.py` | `Client`, `Batch`, `Prediction`, … | First validation layer (types, levels, ranges, no extra fields) |
| `app/errors.py` | handlers | Every input error → the same 422 `{"field", "error"}` format |

Class diagram, data-flow diagrams and formulas: [architecture.md](architecture.md).

## Data-structure choices
1. `frozenset` for the allowed levels of each field (`src/config.py`): O(1) membership test for every incoming value, and immutable, so no code can add a level the model has never seen.
2. `tuple` for the feature order (`config.FEATURES`): the saved model checks the column order, so it must not be changed by accident.
3. `dict` of field name → `FieldRule` object (`RecordValidator._rules`): direct lookup of the rule for each incoming field, exposed read-only through `MappingProxyType`.
4. `collections.Counter` for level counts and problem counts (`DataLoader`): counting without key checks.
5. `list` of `Issue` named tuples (`RecordValidator.validate`): keeps every error in order, so the user can fix them all at once.

## Requirement checklist

| Requirement (instructions §4) | Where |
|---|---|
| 4.1 Core-Python ingestion and validation (csv, loops, exceptions, file handling) | `src/data_loader.py:51-90`, `src/validator.py:124-140` |
| 4.1 Data-structure choices explained (≥ 3) | Data-structure choices above; `src/config.py:23-67` (comments) |
| 4.2 ≥ 4 classes, encapsulation, composition, justified inheritance | `src/validator.py:21-141`, `src/predictor.py:32`, `src/pipeline.py:15-28`; `docs/architecture.md` section 4 |
| 4.3 Preprocessing decisions + reproducible workflow | notebook Part 2 (quality log); `src/preprocessing.py:22-43`; `run.py` |
| 4.4 EDA (≥ 3 plots, ≥ 2 statistical summaries, interpretation) | `../notebooks/exploratory_analysis.ipynb` Part 3 |
| 4.5 ≥ 3 model families, metrics incl. confusion matrix | `src/models.py:70-86`, `src/evaluation.py:23-41`; notebook Parts 5 and 7 |
| 4.6 CV-based tuning, search spaces, test set used once | `src/models.py:17-41, 89-108`; `src/pipeline.py:41-67`; `docs/run_search_output.txt` |
| 4.7 Pipeline + ColumnTransformer, leakage explained, one command | `src/preprocessing.py:1-8`; `src/config.py:27-29`; `python run.py` |
| 4.8 Saved model, loaded once by the app | `models/final_model.pkl`; `src/predictor.py:42`; `app/main.py:26-31` |
| 4.9 FastAPI `/`, `/health`, `/predict`; validation; 3 valid + 1 invalid demo | `app/main.py:47-112`; `app/schemas.py:29`; `app/errors.py`; `docs/api_demo.md` |
| 4.10 ≥ 5 tests, ≥ 2 on own classes, validation + model behaviour | `tests/` (32 tests); output in `docs/test_output.txt` |
| Extra credit: metadata and versioning; batch endpoint; Docker | `models/model_metadata.json`, `GET /model`; `POST /predict_batch`; `Dockerfile` |
