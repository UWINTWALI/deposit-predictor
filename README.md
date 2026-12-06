# Deposit Predictor

**Version 1.0.0** · Python 3.14 · scikit-learn 1.9 · FastAPI

Deposit Predictor estimates how likely a bank client is to open a term deposit,
using only what the bank knows before the call. Call centres can use it to start
with the clients most likely to say yes.

**Live app:** <https://deposit-predictor.onrender.com/>
(API health check: <https://deposit-predictor.onrender.com/health>)

> Hosted on Render's free tier, so the first request after a quiet spell can
> take up to a minute while the server wakes up.

![Deposit Predictor home page](docs/figures/app_home.png)

## Quick start

You need Python 3.14 and Git.

```bash
git clone https://github.com/UWINTWALI/deposit-predictor.git
cd deposit-predictor

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app
```

Open <http://127.0.0.1:8000> and press **Try It**. The example client scores
**70%** with the advice **Call this client**.

### With Docker

```bash
docker compose up --build
```

The app runs at <http://localhost:8000>.

## What you can do

- **Score a client.** Fill in a short form and get a chance of subscribing with clear advice.
- **Build a call list.** Upload a CSV of up to 1,000 clients and download them ranked from most to least promising.
- **Check the model.** See how it was tested, how the calling threshold was set and where it is weak.

The app also has a tutorial, light and dark themes, and settings saved in your browser.

## How the model works

The model learned from 45,211 phone contacts of a Portuguese bank between 2008 and 2010.
About 1 in 9 clients subscribed.

It uses 15 facts known before dialling, such as age, job, balance, loans and the result of
past campaigns. Call length is left out on purpose, because it is only known after the call.

Three model families were tuned with 5-fold cross validation. Gradient boosting was selected,
and a client is marked for a call when their chance is above **13.7%**. That threshold was set
on training data to find at least 60% of subscribers.

Results on 9,043 test clients the model never saw:

| PR-AUC | Recall | Precision | F1 | ROC-AUC |
|---|---|---|---|---|
| 0.471 | 0.611 | 0.390 | 0.476 | 0.806 |

Calling the top 20% of the ranked list reaches 63% of all subscribers. Random calling would
reach 20%.

## API

Interactive documentation is at `/docs` while the app is running.

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service status and model version |
| `GET /model` | Model parameters and test metrics |
| `GET /metrics` | Full evaluation report |
| `POST /predict` | Score one client |
| `POST /predict_batch` | Score up to 1,000 clients |

Example request:

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"age": 39, "job": "services", "marital": "single", "education": "secondary",
       "default": "no", "balance": 91, "housing": "no", "loan": "no",
       "contact": "cellular", "day": 3, "month": "sep", "campaign": 1,
       "pdays": 185, "previous": 1, "poutcome": "success"}'
```

Response:

```json
{"probability": 0.7003, "decision": "call", "threshold": 0.137,
 "risk_band": "0.500-1.000", "band_subscription_rate": 0.641, "model_version": "1.0.0"}
```

Invalid input returns `422` with every problem listed by field. Use `pdays: -1` for a client
who was never contacted before.

## Development

```bash
pytest                         # run the 32 tests
python run.py                  # retrain and confirm the published metrics
python run.py --search         # repeat the full model comparison, about 8 minutes
```

`run.py` saves to `models/retrained_model.pkl` and never replaces the deployed model.

## Project layout

```
app/        FastAPI service and the web interface
src/        data loading, validation, training, evaluation and prediction
models/     the trained model, its metadata and evaluation report
data/raw/   the original dataset
tests/      unit and API tests
docs/       architecture, API examples, project notes and screenshots
run.py      train, evaluate and score from one command
```

## Deployment

The Dockerfile reads the `PORT` variable, so it runs as is on Render, Railway or Google Cloud
Run. On Render, create a **Web Service** from this repository, choose the free plan and set the
health check path to `/health`.

## Limitations

- Campaigns changed a lot between 2008 and 2010 and the model is weaker on new periods. Retrain before each campaign.
- About 6 in 10 recommended calls still end in no. That is the cost of finding most subscribers.
- Age, job and marital status influence the score. Use it to order calls, never to decide how a client is treated.
- The API has no login. Do not use it with real client data without adding authentication.

## Data and credits

Bank Marketing dataset from the UCI Machine Learning Repository, licensed under CC BY 4.0.
Moro, S., Cortez, P. and Rita, P. (2014). A data-driven approach to predict the success of bank
telemarketing. *Decision Support Systems*, 62, 22–31.
