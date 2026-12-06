# API demonstration (recorded requests and real responses)

Recorded 06 December 2026 14:38 against `http://127.0.0.1:8000` (uvicorn, model v1.0.0). Regenerate with `python docs/record_api_demo.py`.

## 1. Health check

Request:

```bash
curl http://127.0.0.1:8000/health
```

Response: **HTTP 200**

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_version": "1.0.0",
  "threshold": 0.137
}
```

## 2. Valid client 1: low score (test row 11933, did not subscribe)

Request:

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
     -d '{"age": 31, "job": "blue-collar", "marital": "single", "education": "unknown", "default": "no", "balance": 813, "housing": "yes", "loan": "no", "contact": "unknown", "day": 20, "month": "jun", "campaign": 18, "pdays": -1, "previous": 0, "poutcome": "unknown"}'
```

Response: **HTTP 200**

```json
{
  "probability": 0.03,
  "decision": "do not call",
  "threshold": 0.137,
  "risk_band": "0.000-0.050",
  "band_subscription_rate": 0.035,
  "model_version": "1.0.0"
}
```

## 3. Valid client 2: medium score (test row 43744, did not subscribe)

Request:

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
     -d '{"age": 27, "job": "unknown", "marital": "single", "education": "tertiary", "default": "no", "balance": 6421, "housing": "no", "loan": "no", "contact": "cellular", "day": 18, "month": "may", "campaign": 3, "pdays": 110, "previous": 4, "poutcome": "failure"}'
```

Response: **HTTP 200**

```json
{
  "probability": 0.2,
  "decision": "call",
  "threshold": 0.137,
  "risk_band": "0.137-0.300",
  "band_subscription_rate": 0.223,
  "model_version": "1.0.0"
}
```

## 4. Valid client 3: high score (test row 44674, subscribed)

Request:

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
     -d '{"age": 39, "job": "services", "marital": "single", "education": "secondary", "default": "no", "balance": 91, "housing": "no", "loan": "no", "contact": "cellular", "day": 3, "month": "sep", "campaign": 1, "pdays": 185, "previous": 1, "poutcome": "success"}'
```

Response: **HTTP 200**

```json
{
  "probability": 0.7003,
  "decision": "call",
  "threshold": 0.137,
  "risk_band": "0.500-1.000",
  "band_subscription_rate": 0.641,
  "model_version": "1.0.0"
}
```

## 5. Invalid client: negative age, wrong month spelling, and the forbidden `duration`

Request:

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
     -d '{"age": -5, "job": "blue-collar", "marital": "single", "education": "unknown", "default": "no", "balance": 813, "housing": "yes", "loan": "no", "contact": "unknown", "day": 20, "month": "May", "campaign": 18, "pdays": -1, "previous": 0, "poutcome": "unknown", "duration": 300}'
```

Response: **HTTP 422**

```json
{
  "detail": [
    {
      "field": "age",
      "error": "Input should be greater than or equal to 18"
    },
    {
      "field": "month",
      "error": "Input should be 'apr', 'aug', 'dec', 'feb', 'jan', 'jul', 'jun', 'mar', 'may', 'nov', 'oct' or 'sep'"
    },
    {
      "field": "duration",
      "error": "must not be sent: call length is only known after the call (target leakage)"
    }
  ]
}
```

## 6. Batch of the 3 valid clients

Request:

```bash
curl -X POST http://127.0.0.1:8000/predict_batch -H "Content-Type: application/json" \
     -d '{"clients": [{"age": 31, "job": "blue-collar", "marital": "single", "education": "unknown", "default": "no", "balance": 813, "housing": "yes", "loan": "no", "contact": "unknown", "day": 20, "month": "jun", "campaign": 18, "pdays": -1, "previous": 0, "poutcome": "unknown"}, {"age": 27, "job": "unknown", "marital": "single", "education": "tertiary", "default": "no", "balance": 6421, "housing": "no", "loan": "no", "contact": "cellular", "day": 18, "month": "may", "campaign": 3, "pdays": 110, "previous": 4, "poutcome": "failure"}, {"age": 39, "job": "services", "marital": "single", "education": "secondary", "default": "no", "balance": 91, "housing": "no", "loan": "no", "contact": "cellular", "day": 3, "month": "sep", "campaign": 1, "pdays": 185, "previous": 1, "poutcome": "success"}]}'
```

Response: **HTTP 200**

```json
{
  "n": 3,
  "n_call": 2,
  "results": [
    {
      "probability": 0.03,
      "decision": "do not call",
      "threshold": 0.137,
      "risk_band": "0.000-0.050",
      "band_subscription_rate": 0.035,
      "model_version": "1.0.0"
    },
    {
      "probability": 0.2,
      "decision": "call",
      "threshold": 0.137,
      "risk_band": "0.137-0.300",
      "band_subscription_rate": 0.223,
      "model_version": "1.0.0"
    },
    {
      "probability": 0.7003,
      "decision": "call",
      "threshold": 0.137,
      "risk_band": "0.500-1.000",
      "band_subscription_rate": 0.641,
      "model_version": "1.0.0"
    }
  ]
}
```
