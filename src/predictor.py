"""Load the saved model once and score new clients."""
import json
import pickle
from pathlib import Path

import pandas as pd

from src import config
from src.validator import RecordValidator

# Score bands and the share of TEST clients in each band who actually
# subscribed (../reports/report_numbers.json, computed 5 Dec 2026).
# A tuple of tuples: fixed reference data that must not change at run time.
RISK_BANDS = (
    # (upper edge, label, observed subscription rate)
    (0.050, "0.000-0.050", 0.035),
    (0.137, "0.050-0.137", 0.072),
    (0.300, "0.137-0.300", 0.223),
    (0.500, "0.300-0.500", 0.423),
    (1.000, "0.500-1.000", 0.641),
)


class InvalidRecordError(ValueError):
    """Raised when a record fails validation; carries every Issue found."""

    def __init__(self, issues):
        super().__init__("; ".join(f"{i.field}: {i.error}" for i in issues))
        self.issues = issues


class Predictor:
    """Responsibility: hold the trained model in memory and turn records into results.

    The pickle is read once, in the constructor. No training ever happens here.
    """

    def __init__(self, model_path=config.MODEL_PATH, metadata_path=config.METADATA_PATH,
                 validator=None):
        self._model_path = Path(model_path)
        with open(self._model_path, "rb") as file:
            self._model = pickle.load(file)
        with open(metadata_path, encoding="utf-8") as file:
            self._metadata = json.load(file)
        self._validator = validator or RecordValidator()
        self._threshold = float(self._model.threshold)

    # ------------------------------------------------------------ read-only views
    @property
    def model_path(self):
        return self._model_path

    @property
    def threshold(self):
        return self._threshold

    @property
    def version(self):
        return self._metadata.get("model_version", "unknown")

    @property
    def metadata(self):
        return json.loads(json.dumps(self._metadata))     # deep copy

    @property
    def validator(self):
        return self._validator

    # ------------------------------------------------------------ scoring
    def _to_frame(self, records):
        """List of dicts -> DataFrame in the exact column order the model expects."""
        return pd.DataFrame(list(records), columns=list(config.FEATURES))

    def predict_proba(self, records, validate=True):
        """Probability of subscribing for each record."""
        records = list(records)
        if validate:
            issues = [issue for record in records for issue in self._validator.validate(record)]
            if issues:
                raise InvalidRecordError(issues)
        return self._model.predict_proba(self._to_frame(records))[:, 1]

    @staticmethod
    def risk_band(probability):
        for upper, label, rate in RISK_BANDS:
            if probability <= upper:
                return label, rate
        return RISK_BANDS[-1][1], RISK_BANDS[-1][2]

    def predict(self, records, validate=True):
        """One result dict per record: probability, decision, band and version."""
        results = []
        for probability in self.predict_proba(records, validate=validate):
            probability = float(probability)
            band, rate = self.risk_band(probability)
            results.append({
                "probability": round(probability, 4),
                "decision": "call" if probability >= self._threshold else "do not call",
                "threshold": round(self._threshold, 4),
                "risk_band": band,
                "band_subscription_rate": rate,
                "model_version": self.version,
            })
        return results
