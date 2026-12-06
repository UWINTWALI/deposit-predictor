"""FastAPI app: loads the saved model ONCE at startup and serves predictions.

Run locally:   uvicorn app.main:app --reload
Endpoints:     GET /  (web app)    GET /api   GET /health   GET /model   GET /metrics
               POST /predict       POST /predict_batch
"""
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.errors import record_error_handler, schema_error_handler
from app.schemas import Batch, BatchPrediction, Client, Health, Prediction
from src import config
from src.predictor import InvalidRecordError, Predictor
from src.samples import SAMPLE_CLIENTS

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # the pickle and the evaluation report are read here, once;
    # every request reuses app.state.predictor and app.state.report
    app.state.predictor = Predictor()
    with open(config.REPORT_PATH, encoding="utf-8") as file:
        app.state.report = json.load(file)
    yield


app = FastAPI(title="Deposit Predictor", version="1.0.0", lifespan=lifespan,
              description="Estimates a bank client's chance of subscribing to a "
                          "term deposit, before the call.")
app.add_exception_handler(RequestValidationError, schema_error_handler)
app.add_exception_handler(InvalidRecordError, record_error_handler)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _predictor(request: Request) -> Predictor:
    return request.app.state.predictor


@app.get("/", include_in_schema=False)
def home():
    """The web app (single page with side navigation)."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api")
def api_index(request: Request):
    """Machine-readable description of the service, the fields and 3 example clients."""
    return {"name": "Deposit Predictor", "version": _predictor(request).version,
            "endpoints": {"GET /health": "service status",
                          "GET /model": "model metadata and metrics",
                          "GET /metrics": "evaluation report for the metrics page",
                          "POST /predict": "score one client",
                          "POST /predict_batch": "score up to 1,000 clients",
                          "GET /docs": "interactive documentation"},
            "fields": _field_spec(),
            "examples": list(SAMPLE_CLIENTS)}


def _field_spec():
    """Allowed levels and ranges for every input, straight from src/config.py.
    The web page builds its form from this, so there is one source of truth."""
    spec = {}
    for name in config.FEATURES:
        if name in config.LEVELS:
            spec[name] = {"levels": sorted(config.LEVELS[name])}
        else:
            low, high = config.NUMERIC_RANGES[name]
            spec[name] = {"min": low, "max": high}
    spec["pdays"]["never"] = config.PDAYS_NEVER
    return spec


@app.get("/health", response_model=Health)
def health(request: Request):
    predictor = getattr(request.app.state, "predictor", None)
    return Health(status="ok" if predictor else "starting", model_loaded=predictor is not None,
                  model_version=predictor.version if predictor else "",
                  threshold=round(predictor.threshold, 4) if predictor else 0.0)


@app.get("/model")
def model_info(request: Request):
    """Version, parameters, threshold, CV and test metrics from model_metadata.json."""
    return _predictor(request).metadata


@app.get("/metrics")
def metrics(request: Request):
    """Model comparison, confusion matrices, gain, score bands and time check
    (models/model_report.json, built from the analysis by tools/build_model_report.py)."""
    return request.app.state.report


@app.post("/predict", response_model=Prediction)
def predict(client: Client, request: Request):
    # layer 1 (pydantic) has passed; layer 2 (RecordValidator) runs inside predict()
    return _predictor(request).predict([client.model_dump()])[0]


@app.post("/predict_batch", response_model=BatchPrediction)
def predict_batch(batch: Batch, request: Request):
    results = _predictor(request).predict([c.model_dump() for c in batch.clients])
    return BatchPrediction(n=len(results), results=results,
                           n_call=sum(r["decision"] == "call" for r in results))
