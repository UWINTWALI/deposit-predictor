"""Tests for model and pipeline behaviour: Predictor, Evaluator, preprocessing."""
import math

import numpy as np
import pandas as pd
import pytest

from src import config
from src.evaluation import Evaluator
from src.predictor import InvalidRecordError, Predictor
from src.preprocessing import build_preprocessor
from src.samples import SAMPLE_CLIENTS


@pytest.fixture(scope="module")
def predictor():
    return Predictor()


def test_probabilities_are_valid_and_decision_follows_threshold(predictor):
    results = predictor.predict(SAMPLE_CLIENTS)
    assert len(results) == 3
    for result in results:
        assert 0.0 <= result["probability"] <= 1.0
        expected = "call" if result["probability"] >= predictor.threshold else "do not call"
        assert result["decision"] == expected


def test_decision_matches_the_saved_model_predict(predictor):
    frame = pd.DataFrame(list(SAMPLE_CLIENTS), columns=list(config.FEATURES))
    model_labels = predictor._model.predict(frame)
    ours = [r["decision"] == "call" for r in predictor.predict(SAMPLE_CLIENTS)]
    assert ours == [bool(label) for label in model_labels]


def test_samples_rank_low_medium_high(predictor):
    p = predictor.predict_proba(SAMPLE_CLIENTS)
    assert p[0] < predictor.threshold < p[1] < p[2]


def test_predict_proba_keeps_rows_and_sums_to_one(predictor):
    frame = pd.DataFrame(list(SAMPLE_CLIENTS) * 4, columns=list(config.FEATURES))
    both = predictor._model.predict_proba(frame)
    assert both.shape == (12, 2)
    assert np.allclose(both.sum(axis=1), 1.0)


def test_predictor_refuses_invalid_records(predictor):
    bad = dict(SAMPLE_CLIENTS[0], age=200, duration=60)
    with pytest.raises(InvalidRecordError) as info:
        predictor.predict([bad])
    assert {i.field for i in info.value.issues} == {"age", "duration"}


def test_saved_model_facts_match_metadata(predictor):
    gb = predictor._model.estimator_.named_steps["model"]
    assert gb.n_iter_ == 118                         # early stopping used 118 of 400 trees
    base_rate = 1 / (1 + math.exp(-gb._baseline_prediction.item()))
    assert abs(base_rate - 0.117) < 0.001            # sigma(F0) = share of "yes"
    assert round(predictor.threshold, 3) == predictor.metadata["threshold"]


def test_metrics_from_confusion_matrix_match_metadata(predictor):
    tn, fp, fn, tp = 6973, 1012, 412, 646            # test-set confusion matrix
    precision, recall = tp / (tp + fp), tp / (tp + fn)
    f1 = 2 * precision * recall / (precision + recall)
    expected = predictor.metadata["test_metrics"]
    assert round(precision, 4) == expected["precision"]
    assert round(recall, 4) == expected["recall"]
    assert round(f1, 4) == expected["f1"]


def test_evaluator_counts_and_gain():
    y = np.array([1, 0, 1, 0, 0, 0, 0, 0, 0, 1])
    p = np.array([0.9, 0.8, 0.7, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.05])
    report = Evaluator(threshold=0.5).evaluate(y, p)
    assert report["confusion_matrix"] == {"tn": 6, "fp": 1, "fn": 1, "tp": 2}
    assert report["precision"] == round(2 / 3, 4)
    assert report["gain"]["top_10pct"] == round(1 / 3, 4)


@pytest.mark.filterwarnings("ignore:n_quantiles")
def test_preprocessor_output_shape_and_unseen_level():
    train = pd.DataFrame(list(SAMPLE_CLIENTS) * 5, columns=list(config.FEATURES))
    prep = build_preprocessor().fit(train)
    new = dict(SAMPLE_CLIENTS[0], job="student")        # level not seen in this tiny fit
    out = prep.transform(pd.DataFrame([new], columns=list(config.FEATURES)))
    assert out.shape[0] == 1 and np.isfinite(out).all()
