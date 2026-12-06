# Deposit Predictor: who should the bank call first?

End-to-end Python analytics solution for the CMU-Africa 04-638 *Programming for
Data Analytics* final project: data validation, EDA, model selection, a saved
model, a FastAPI service with a web app (side menu, dark theme, model metrics,
tutorial), tests and a Docker image.

---

## Quick start (recommended steps)

Open a terminal and run these steps **in order**. Steps 1–3 are needed only the
first time.

**Step 1: go into the app folder**
```bash
cd C:\Users\hp\Desktop\Fall_2026\PDA\Project_Final_PDA\analytics_project\deposit_app
```

**Step 2: create and turn on a virtual environment**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**Step 3: install the packages**
```bash
pip install -r requirements.txt
```

**Step 4: check that everything works** (expect `32 passed`)
```bash
pytest
```

**Step 5: start the app**
```bash
uvicorn app.main:app --reload
```

**Step 6: open the app in your browser:** <http://127.0.0.1:8000>
On the Home page click **Try It**. You should see **70%** and the
recommendation **Call**. Use the side menu for the other pages. To stop the app, press `Ctrl + C` in the terminal.

Next time, you only need steps 1, 2 (just `.venv\Scripts\activate`) and 5.

### Other commands (optional)

| What | Command (run inside `deposit_app`) |
|---|---|
| Interactive API page | <http://127.0.0.1:8000/docs> (while the app is running) |
| Score 3 sample clients in the terminal | `python run.py --infer-only` |
| Retrain the model and check the results (~20 s) | `python run.py` (expect `Reproduction check: PASS`) |
| Retrain and repeat the full model comparison (~8 min) | `python run.py --search` |
| Run with Docker instead of steps 2–5 | `docker build -t deposit-predictor .` then `docker run -p 8000:8000 deposit-predictor` and open <http://localhost:8000> |
| Same with Docker Compose | `docker compose up --build` |

---

### Put the app online (free, with the Dockerfile)

Streamlit Cloud cannot run this app: it only runs Streamlit scripts, not Docker or FastAPI.
Render runs the `Dockerfile` as it is.

1. Create a new **empty** GitHub repository, for example `deposit-predictor`.
2. From the `deposit_app` folder, push this folder to it:
   ```bash
   git init
   git add .
   git commit -m "Deposit Predictor app"
   git branch -M main
   git remote add origin https://github.com/<your-username>/deposit-predictor.git
   git push -u origin main
   ```
3. On <https://render.com>, sign in with GitHub, then **New → Web Service** and pick the repository.
4. Render detects the `Dockerfile`. Choose the **Free** instance type, leave the rest, click **Deploy**.
5. After the build (about 5 minutes) the app is live at `https://<name>.onrender.com`.
   Set **Health Check Path** to `/health` in the service settings.

Every `git push` to `main` redeploys. On the free plan the app sleeps after 15 minutes without
visits; the first visit afterwards takes about a minute to wake it.

## 1. Problem and dataset

| | |
|---|---|
| **Question** | *Before the call*, how likely is a bank client to subscribe to a term deposit, so that the bank can call the most promising clients first? |
| **Project type** | Binary classification |
| **Dataset** | UCI Machine Learning Repository, *Bank Marketing*, file `bank-full.csv` (Moro, Cortez & Rita, 2014), licence CC BY 4.0. Included in `data/raw/`. |
| **Size** | 45,211 phone contacts of a Portuguese bank, May 2008 – Nov 2010; 16 inputs + target |
| **Target** | `y` = subscribed (yes 11.7%, no 88.3%) |
| **Inputs used** | 15 facts known before the call: age, job, marital, education, default, balance, housing, loan, contact, day, month, campaign, pdays, previous, poutcome |
| **Excluded** | `duration` (call length): only known *after* the call, so using it would be target leakage |
| **Success criterion** | On the untouched test set: precision ≥ 0.30, recall ≥ 0.60, F1 ≥ 0.40, PR-AUC ≥ 0.45. All four are met. |

## 2. Installation

Python **3.14** (tested with 3.14.6 on Windows 11). The versions in
`requirements.txt` are pinned to the ones used to train the model; a different
scikit-learn version may not load `models/final_model.pkl`.

```bash
cd analytics_project/deposit_app
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

## 3. How to run

| Task | Command |
|---|---|
| Score 3 sample clients with the saved model | `python run.py --infer-only` |
| **Reproduce training + evaluation + inference** (≈ 20 s) | `python run.py` |
| Same, plus the full CV tuning of all 3 model families (≈ 8 min) | `python run.py --search` |
| Start the API and web app | `uvicorn app.main:app --reload` → <http://127.0.0.1:8000> |
| Run the tests | `pytest` |
| Run with Docker | `docker build -t deposit-predictor .` then `docker run -p 8000:8000 deposit-predictor` |
| … or with Docker Compose | `docker compose up --build` |

`python run.py` retrains the selected model with the parameters in
`models/model_metadata.json` and `random_state=42`, writes it to
`models/retrained_model.pkl`, evaluates it once on the test split and checks
that every metric is within ±0.002 of the metadata. **It never overwrites
`models/final_model.pkl`.** Last run (6 Dec 2026): every metric identical
(difference +0.0000), 118 trees, threshold 0.137 (`docs/run_search_output.txt`).

The Docker image contains only `src/`, `app/`, the final model and its
metadata (see `.dockerignore`). It runs as a non-root user and has a health
check on `/health`.

### Web app

Open <http://127.0.0.1:8000>. A side menu (a ☰ button on phones) leads to:

| Page | What it does |
|---|---|
| **Home** | Purpose, key numbers (from `/model` and `/metrics`), buttons *Score a client*, *Try It*, *How it works* |
| **Score a client** | Form → chance ring with the threshold mark, Call / Not now, what the score meant in the past; copy result; last 5 estimates |
| **Batch call list** | Example table of the 15 required columns; upload a CSV (`,` or `;`, ≤ 1,000 rows) or use the 3 samples → clients ranked by chance → *Download call list*. A wrong file (not CSV, empty, missing columns, invalid values) opens a warning pop-up listing each problem by row |
| **Model metrics** | Test KPIs, CV model comparison, chosen vs default threshold with confusion matrix, gain, score bands, time drift, parameters |
| **Tutorial** | Four steps and a field guide |
| **About** | Purpose, data, method, limits and responsible use |
| **Settings** | Theme (system / light / dark), density, field hints, decimals, recent-estimates history, reset; saved in the browser only |

Front-end files (plain HTML, CSS and JavaScript, no build step, no external fonts or CDNs):
`app/static/index.html`, `css/style.css`, and `js/core.js` (helpers, settings, router),
`score.js`, `batch.js`, `metrics.js`, `main.js` (start-up). The numbers in the cards, charts and
tables are read from the API at start-up; the explanatory text quotes the same
figures from the report. Screenshots: `docs/figures/app_*.png`.

## 4. API usage

| Method and path | Returns |
|---|---|
| `GET /` | The web app (see *Web app* below) |
| `GET /api` | Service name, version, endpoint list and the allowed value of every field |
| `GET /health` | `{"status": "ok", "model_loaded": true, "model_version": "1.0.0", "threshold": 0.137}` |
| `GET /model` | Model metadata: version, parameters, threshold, CV and test metrics |
| `GET /metrics` | Evaluation report shown on the *Model metrics* page: CV comparison, both thresholds with confusion matrices, gain, score bands, time drift |
| `POST /predict` | One client in, one result out |
| `POST /predict_batch` | `{"clients": [...]}` (1–1,000) → `{"n", "n_call", "results": [...]}` |
| `GET /docs` | Interactive OpenAPI documentation |

Request body for `/predict` (all 15 fields required; text values exactly as in
the data, for example `"month": "may"`; `pdays = -1` means never contacted):

```json
{"age": 39, "job": "services", "marital": "single", "education": "secondary",
 "default": "no", "balance": 91, "housing": "no", "loan": "no",
 "contact": "cellular", "day": 3, "month": "sep", "campaign": 1,
 "pdays": 185, "previous": 1, "poutcome": "success"}
```

Recorded responses from the running server (three real test-set clients;
full requests in [`docs/api_demo.md`](docs/api_demo.md)):

| Client | HTTP | Response |
|---|---|---|
| 1 (row 11933, did not subscribe) | 200 | `{"probability": 0.03, "decision": "do not call", "threshold": 0.137, "risk_band": "0.000-0.050", "band_subscription_rate": 0.035, "model_version": "1.0.0"}` |
| 2 (row 43744, did not subscribe) | 200 | `{"probability": 0.2, "decision": "call", "threshold": 0.137, "risk_band": "0.137-0.300", "band_subscription_rate": 0.223, "model_version": "1.0.0"}` |
| 3 (row 44674, subscribed) | 200 | `{"probability": 0.7003, "decision": "call", "threshold": 0.137, "risk_band": "0.500-1.000", "band_subscription_rate": 0.641, "model_version": "1.0.0"}` |

Invalid request (client 1 with `"age": -5`, `"month": "May"` and a `duration` field):

```json
HTTP 422
{"detail": [
  {"field": "age", "error": "Input should be greater than or equal to 18"},
  {"field": "month", "error": "Input should be 'apr', 'aug', 'dec', 'feb', 'jan', 'jul', 'jun', 'mar', 'may', 'nov', 'oct' or 'sep'"},
  {"field": "duration", "error": "must not be sent: call length is only known after the call (target leakage)"}
]}
```

Every bad input returns 422 with *all* problems listed, never a 500.
`risk_band` and `band_subscription_rate` give the share of test clients in
that score band who actually subscribed. The web app shows this as "Clients
scored 0.500 to 1.000 subscribed about 64% of the time in past campaigns."

## 5. Project structure

```
analytics_project/
├── notebooks/               exploratory_analysis.ipynb: validation, EDA, model selection (with outputs)
├── data/                    raw file + processed train/test splits used by the notebook
├── models/                  the model as saved by the notebook
├── reports/                 model_performance_report.pdf (+ .tex, figures, script)
└── deposit_app/             ← THE APPLICATION (self-contained; this README)
    ├── src/                 the analytics code (classes below)
    ├── app/                 FastAPI service: main.py, schemas.py, errors.py, static/ (web app)
    ├── models/              copy of final_model.pkl + model_metadata.json + model_report.json used by the app
    ├── data/raw/            copy of bank-full.csv, bank-names.txt (for run.py retraining)
    ├── tests/               test_validator.py, test_predictor.py, test_api.py (32 tests)
    ├── docs/                architecture.md (diagrams + formulas), api_demo.md, test_output.txt, figures/
    ├── tools/               build_model_report.py: makes models/model_report.json from reports/report_numbers.json
    ├── run.py               one command: train → evaluate → save → infer
    ├── requirements.txt     pinned dependencies
    ├── pytest.ini
    ├── Dockerfile, docker-compose.yml, .dockerignore
    └── README.md
```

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

Class diagram, data-flow diagrams and the model's formulas: [`docs/architecture.md`](docs/architecture.md).

**Data-structure choices** (rubric 4.1):
1. `frozenset` for the allowed levels of each field (`src/config.py`): O(1) membership test for every incoming value, and immutable, so no code can add a level the model has never seen.
2. `tuple` for the feature order (`config.FEATURES`): the saved model checks the column order, so it must not be changed by accident.
3. `dict` of field name → `FieldRule` object (`RecordValidator._rules`): direct lookup of the rule for each incoming field, exposed read-only through `MappingProxyType`.
4. `collections.Counter` for level counts and problem counts (`DataLoader`): counting without key checks.
5. `list` of `Issue` named tuples (`RecordValidator.validate`): keeps every error in order, so the user can fix them all at once.

## 6. Results summary

5-fold stratified cross-validation on the 36,168 training rows (same folds for
every model), selected by PR-AUC. Reproduced by `python run.py --search`
(`docs/run_search_output.txt`):

| Model | Search | Selected parameters | CV PR-AUC |
|---|---|---|---|
| Always "no" (baseline) | – | – | 0.117 |
| Logistic regression | Grid, 24 settings | C = 0.1, L1 penalty, no class weight | 0.404 |
| Random forest | Random, 20 settings | 400 trees, min 5 per leaf, max_features sqrt, no depth limit | 0.445 |
| **Gradient boosting (HistGB)** | Random, 30 settings | **learning rate 0.05, max 400 trees (118 used, early stopping), 31 leaves, min 50 per leaf, L2 1.0** | **0.451** |

Threshold: **0.137**, the best F1 with recall ≥ 0.60 on out-of-fold training
predictions (the test set was not used).

**Single final test evaluation** (9,043 clients, 1,058 subscribers):

| Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|
| 0.843 | 0.390 | 0.611 | 0.476 | 0.806 | 0.471 |

Confusion matrix: TN 6,973 · FP 1,012 · FN 412 · TP 646. Calling the top 20%
of the ranked list reaches 63.4% of all subscribers (random calling: 20%). The
same model at the default 0.5 threshold finds only 24.3% of subscribers
(precision 0.641, F1 0.352). Details: `../reports/model_performance_report.pdf`.

## 7. Limitations

- **Time drift.** Subscription rates rose from about 3% to 33% over the file as the bank changed its campaigns. Trained on earlier periods and tested on later ones, the model reaches PR-AUC ≈ 0.18 (ROC-AUC ≈ 0.575), so the random-split test score is **optimistic** for a future campaign. Retrain and re-set the threshold before each campaign.
- **Weak information for new clients.** 81.5% of test clients were never contacted before; for them PR-AUC is 0.322, compared with 0.659 for clients with a history. The file has no income, product or economic data.
- **Low precision by design.** About 6 of 10 calls still end in "no"; this is the planned cost of finding 61% of subscribers.
- **Input range.** Values outside the training range (for example age above 95) are rejected rather than extrapolated.
- **Ethics.** Age, job and marital status influence the score. The score should order a call list, never decide how a client is treated. Personal data must stay inside the bank, and the API has no authentication, so do not expose it publicly without adding it.

## 8. Requirement checklist

| Requirement (instructions §4) | Where |
|---|---|
| 4.1 Core-Python ingestion and validation (csv, loops, exceptions, file handling) | `src/data_loader.py:51-90`, `src/validator.py:124-140` |
| 4.1 Data-structure choices explained (≥ 3) | Section 5 above; `src/config.py:23-67` (comments) |
| 4.2 ≥ 4 classes, encapsulation, composition, justified inheritance | `src/validator.py:21-141`, `src/predictor.py:32`, `src/pipeline.py:15-28`; `docs/architecture.md` §4 |
| 4.3 Preprocessing decisions + reproducible workflow | notebook Part 2 (quality log); `src/preprocessing.py:22-43`; `run.py` |
| 4.4 EDA (≥ 3 plots, ≥ 2 statistical summaries, interpretation) | `../notebooks/exploratory_analysis.ipynb` Part 3 |
| 4.5 ≥ 3 model families, metrics incl. confusion matrix | `src/models.py:70-86`, `src/evaluation.py:23-41`; notebook Parts 5 and 7 |
| 4.6 CV-based tuning, search spaces, test set used once | `src/models.py:17-41, 89-108`; `src/pipeline.py:41-67`; `docs/run_search_output.txt` |
| 4.7 Pipeline + ColumnTransformer, leakage explained, one command | `src/preprocessing.py:1-8`; `src/config.py:27-29`; `python run.py` |
| 4.8 Saved model, loaded once by the app | `models/final_model.pkl`; `src/predictor.py:42`; `app/main.py:26-31` |
| 4.9 FastAPI `/`, `/health`, `/predict`; validation; 3 valid + 1 invalid demo | `app/main.py:47-112`; `app/schemas.py:29`; `app/errors.py`; `docs/api_demo.md` |
| 4.10 ≥ 5 tests, ≥ 2 on own classes, validation + model behaviour | `tests/` (32 tests); output in `docs/test_output.txt` |
| Extra credit: metadata and versioning; batch endpoint; Docker | `models/model_metadata.json`, `GET /model`; `POST /predict_batch`; `Dockerfile` |

## References

Moro, S., Cortez, P., & Rita, P. (2014). A data-driven approach to predict the
success of bank telemarketing. *Decision Support Systems*, 62, 22–31.
Dataset: UCI Machine Learning Repository, Bank Marketing (CC BY 4.0).
