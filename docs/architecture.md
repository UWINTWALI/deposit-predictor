# Architecture and mathematics of the Deposit Predictor

Every number below was checked on this machine against `models/final_model.pkl`,
`models/model_metadata.json` and `../reports/report_numbers.json`
(see `tests/test_predictor.py::test_saved_model_facts_match_metadata`).
The diagrams are Mermaid code: GitHub and VS Code draw them directly. For PNG copies paste
each block into <https://mermaid.live> and export (not done yet). App screenshots: `docs/figures/app_*.png`.

---

## 1. System overview: from raw data to a prediction

```mermaid
flowchart LR
  subgraph OFFLINE["Offline · run.py (training, once)"]
    A[bank-full.csv<br/>45,211 rows] --> B[DataLoader<br/>csv module, header + type checks,<br/>Counter of levels]
    B --> C[Drop 'duration'<br/>leakage]
    C --> D[Stratified 80/20 split<br/>random_state 42]
    D -->|train 36,168| E[ModelTrainer<br/>5-fold stratified CV<br/>Grid / Randomized search<br/>LR · RF · HistGB]
    E --> F[Select by CV PR-AUC<br/>HistGB 0.451]
    F --> G[Threshold from out-of-fold<br/>scores: best F1, recall ≥ 0.60<br/>→ 0.137]
    G --> H[(final_model.pkl<br/>+ model_metadata.json)]
    D -->|test 9,043<br/>used ONCE| I[Evaluator<br/>PR-AUC 0.471 · F1 0.476]
    H --> I
  end
  subgraph ONLINE["Online · FastAPI in Docker (serving)"]
    H -->|load once at startup| P[Predictor]
    U[Browser UI / curl] -->|POST /predict JSON| V[pydantic schema]
    V --> W[RecordValidator<br/>FieldRule objects]
    W -->|valid| P
    V -->|invalid| X[422 + field errors]
    W -->|invalid| X
    P --> Y[JSON: probability,<br/>decision, band, version]
    Y --> U
  end
```

## 2. Inside the saved model

```mermaid
flowchart TB
  IN["Raw client (15 fields)"] --> CT
  subgraph CT["ColumnTransformer (fitted on training rows only)"]
    N1["age, day → StandardScaler"]
    N2["balance, campaign, previous →<br/>QuantileTransformer (normal)"]
    N3["pdays → SimpleImputer(-1 → median)<br/>+ 'never contacted' flag → RobustScaler"]
    N4["9 categoricals → OneHotEncoder<br/>(44 columns, unseen → all zeros)"]
  end
  CT --> V51["51-number vector x"]
  V51 --> GB
  subgraph GB["HistGradientBoostingClassifier"]
    B0["start: F₀ = log-odds of base rate = −2.021"] --> T1["+ η·tree₁(x)"] --> T2["+ η·tree₂(x)"] --> TD["… + η·tree₁₁₈(x)"]
  end
  GB --> S["p = σ(F(x)) = 1 / (1 + e^(−F(x)))"]
  S --> TH{"p ≥ 0.137 ?"}
  TH -->|yes| C1["Call"]
  TH -->|no| C0["Don't call (yet)"]
```

51 inputs = 2 (age, day) + 3 (skewed) + 2 (pdays and its flag) + 44 one-hot
columns (12 jobs + 3 marital + 4 education + 2 + 2 + 2 + 3 contact + 12 months + 4 poutcome).

## 3. Request lifecycle

```mermaid
sequenceDiagram
  participant U as User (UI)
  participant API as FastAPI /predict
  participant S as pydantic schema
  participant R as RecordValidator
  participant P as Predictor (model in memory)
  U->>API: POST client JSON
  API->>S: parse types, levels, ranges, forbid extras
  alt schema error
    S-->>U: 422 + field messages
  end
  API->>R: business rules (ranges, duration)
  alt rule error
    R-->>U: 422 + field messages
  end
  API->>P: DataFrame (1 row, FEATURES order)
  P->>P: predict_proba → p ; p ≥ 0.137 ?
  P-->>API: probability, decision, band, version
  API-->>U: 200 JSON → UI renders % + bar + advice
```

Two validation layers on purpose: pydantic checks the *shape* of the request
(types, allowed levels, ranges, no extra fields), and `RecordValidator` checks
the *business rules* again inside `Predictor`, so `run.py`, the tests and any
future caller that bypasses the API are protected too. Both read their limits
from `src/config.py`.

## 4. Classes

```mermaid
classDiagram
  class DataLoader {
    -_path
    -_records: list~dict~
    -_level_counts: dict~str, Counter~
    -_problems: Counter
    +load_records() list~dict~
    +to_dataframe(drop_leaky) DataFrame
    +n_rows / problems / level_counts
  }
  class FieldRule {
    <<abstract>>
    -_name
    +check(value) str|None
  }
  class NumericRule { -_minimum -_maximum -_special_values: frozenset }
  class CategoricalRule { -_levels: frozenset }
  class ForbiddenRule { -_reason }
  class RecordValidator {
    -_rules: dict~str, FieldRule~
    -_required: tuple
    +validate(record) list~Issue~
    +is_valid(record) bool
  }
  class ModelTrainer {
    +cv_folds() / candidates() / search()
    +build_selected(params)
    +choose_threshold(pipeline, X, y) float
    +fit_final() / save()
  }
  class Evaluator {
    -_threshold
    +evaluate(y, p) dict
    +gain_table(y, p) dict
  }
  class Predictor {
    -_model  (loaded once)
    -_metadata
    -_validator: RecordValidator
    +predict(records) list~dict~
    +threshold / version / metadata
  }
  class AnalyticsPipeline {
    +prepare_data()
    +train(output_path, search)
    +infer(records)
  }
  FieldRule <|-- NumericRule
  FieldRule <|-- CategoricalRule
  FieldRule <|-- ForbiddenRule
  RecordValidator o-- FieldRule
  Predictor o-- RecordValidator
  AnalyticsPipeline *-- DataLoader
  AnalyticsPipeline *-- RecordValidator
  AnalyticsPipeline *-- ModelTrainer
  AnalyticsPipeline ..> Evaluator
  AnalyticsPipeline ..> Predictor
```

| Class | File | Single responsibility |
|---|---|---|
| `DataLoader` | `src/data_loader.py` | Read the raw CSV with core Python, check its structure, count levels |
| `FieldRule` + 3 subclasses | `src/validator.py` | One rule for one field, same `check()` interface |
| `RecordValidator` | `src/validator.py` | Decide whether a client record is safe to score; report all problems |
| `ModelTrainer` | `src/models.py` | Build, tune and fit models; choose the threshold; save |
| `Evaluator` | `src/evaluation.py` | Metrics, confusion matrix, gain table |
| `Predictor` | `src/predictor.py` | Hold the model in memory; turn records into results |
| `AnalyticsPipeline` | `src/pipeline.py` | Connect the parts (composition) for `run.py` |

Why this is easier to maintain: each class can be tested alone (30 tests do
this), a new validation rule is one new `FieldRule` subclass, a new model family
is one entry in `ModelTrainer.candidates()`, and the API never touches
scikit-learn directly; it only talks to `Predictor`.

---

## 5. The mathematics of the selected model

**Notation.** $x_i$ = client $i$'s 51 transformed features, $y_i\in\{0,1\}$ =
subscribed or not, $n = 36{,}168$ training rows.

**1. Additive model in log-odds.**

$$F_M(x) = F_0 + \eta \sum_{m=1}^{M} f_m(x), \qquad F_0=\ln\frac{\bar y}{1-\bar y}\approx -2.021,\ \ \eta=0.05,\ \ M=118$$

The score starts at the log-odds of the 11.7% base rate, and each of the 118
small trees $f_m$ nudges it up or down by a step shrunk by the learning rate $\eta$.

**2. Probability.**

$$\hat p(x)=\sigma\big(F_M(x)\big)=\frac{1}{1+e^{-F_M(x)}}$$

The sigmoid turns the score into a number between 0 and 1; for the starting
score, $\sigma(-2.021)=0.117$, the share of subscribers.

**3. Loss minimised (binary cross-entropy / log-loss).**

$$\mathcal L=-\sum_{i=1}^{n}\Big[y_i\ln\hat p_i+(1-y_i)\ln(1-\hat p_i)\Big]$$

The model is punished heavily when it is confident and wrong.

**4. What each new tree learns.**

$$g_i=\frac{\partial \mathcal L}{\partial F}= \hat p_i-y_i,\qquad h_i=\frac{\partial^2 \mathcal L}{\partial F^2}=\hat p_i(1-\hat p_i)$$

$g_i$ says in which direction client $i$'s score is wrong and by how much;
$h_i$ says how sure the model already is about that client.

**5. Leaf value** (Newton step with L2 penalty $\lambda=1.0$):

$$w_j^{*}=-\frac{G_j}{H_j+\lambda},\qquad G_j=\sum_{i\in I_j}g_i,\quad H_j=\sum_{i\in I_j}h_i$$

Each leaf moves the score of its clients by the average correction they need,
shrunk towards zero by $\lambda$ so that small leaves cannot overreact.

**6. Split choice (gain).**

$$\text{Gain}=\tfrac12\left[\frac{G_L^2}{H_L+\lambda}+\frac{G_R^2}{H_R+\lambda}-\frac{(G_L+G_R)^2}{H_L+H_R+\lambda}\right]$$

A split is worth making when the two groups need clearly different corrections.
(scikit-learn drops the constant ½; this does not change which split wins.)
Candidate splits are searched over **histogram bins**: each feature is bucketed
into at most 255 bins, so a search costs $O(\text{bins})$ instead of $O(n)$, the
"Hist" in the name. Limits: at most 31 leaves per tree and 50 clients per leaf.
**Early stopping** holds back 10% of the training rows and stops when the
validation loss has not improved for 10 rounds; here after **118** of 400 trees.

**7. Decision rule** (threshold set on out-of-fold CV scores, never on the test set):

$$\hat y=\mathbb 1\big[\hat p(x)\ge t\big],\qquad t^*=\arg\max_{t}\ F_1(t)\ \ \text{s.t.}\ \ \text{Recall}(t)\ge0.60\ \Rightarrow\ t^*=0.137$$

Call every client whose chance is at least 13.7%: the lowest bar that keeps the
best balance while still finding 60% of subscribers in cross-validation.

**8. Evaluation** (test set: TP = 646, FP = 1,012, FN = 412, TN = 6,973):

$$\text{Precision}=\frac{TP}{TP+FP}=0.390,\quad \text{Recall}=\frac{TP}{TP+FN}=0.611,\quad F_1=\frac{2PR}{P+R}=0.476$$

$$\text{PR-AUC (average precision)}=\sum_k (R_k-R_{k-1})\,P_k = 0.471\quad(\text{random baseline}=0.117)$$

39% of called clients subscribe, 61% of all subscribers are reached, and the
ranking is four times better than calling at random.

**9. Preprocessing** (all statistics learnt from training folds only):

- standard scaling $z=(x-\mu_{train})/\sigma_{train}$ (age, day)
- quantile transform $z=\Phi^{-1}\big(\hat F_{train}(x)\big)$ (balance, campaign, previous)
- robust scaling $z=(x-\text{median})/\text{IQR}$ (pdays, after $-1\to$ median plus a flag)
- one-hot encoding $e_k = \mathbb 1[x=\text{level}_k]$ (9 categorical fields)

Because $\mu$, $\sigma$, $\hat F$, the median, the IQR and the level lists all live
inside the Pipeline, cross-validation refits them on each training fold and the
test rows never influence them: this is the leakage guarantee.
