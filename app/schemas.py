"""Request and response shapes (first validation layer, done by pydantic).

The allowed levels and ranges come from src/config.py, so the API, the
RecordValidator and the UI all use the same values.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src import config

MAX_BATCH = 1000


def _levels(name):
    """Literal type built from the frozenset of allowed levels, e.g. Literal['no', 'yes']."""
    return Literal[tuple(sorted(config.LEVELS[name]))]


def _range(name):
    low, high = config.NUMERIC_RANGES[name]
    return Field(ge=low, le=high)


class Client(BaseModel):
    """One client, described only by facts known BEFORE the call."""
    # extra="forbid": unknown fields such as `duration` are rejected, not ignored
    # strict=True: "35" (text) is not silently turned into 35
    model_config = ConfigDict(extra="forbid", strict=True)

    age: int = _range("age")
    job: _levels("job")
    marital: _levels("marital")
    education: _levels("education")
    default: _levels("default")
    balance: int = _range("balance")
    housing: _levels("housing")
    loan: _levels("loan")
    contact: _levels("contact")
    day: int = _range("day")
    month: _levels("month")
    campaign: int = _range("campaign")
    pdays: int = Field(ge=config.PDAYS_NEVER, le=config.NUMERIC_RANGES["pdays"][1])
    previous: int = _range("previous")
    poutcome: _levels("poutcome")

    @field_validator("pdays")
    @classmethod
    def pdays_not_zero(cls, value):
        if value == 0:
            raise ValueError("use -1 for 'never contacted'; 0 does not occur")
        return value


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clients: list[Client] = Field(min_length=1, max_length=MAX_BATCH)


class Prediction(BaseModel):
    probability: float
    decision: Literal["call", "do not call"]
    threshold: float
    risk_band: str
    band_subscription_rate: float
    model_version: str


class BatchPrediction(BaseModel):
    n: int
    n_call: int
    results: list[Prediction]


class Health(BaseModel):
    status: str
    model_loaded: bool
    model_version: str
    threshold: float
