"""Candidate models, cross-validated tuning, threshold choice and saving."""
import pickle
from pathlib import Path

import numpy as np
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import (FixedThresholdClassifier, GridSearchCV,
                                     RandomizedSearchCV, StratifiedKFold,
                                     cross_val_predict)

from src import config
from src.preprocessing import make_pipeline

# Search spaces used in the notebook (Part 6). Keys use the pipeline step name.
SEARCH_SPACES = {
    "Logistic regression": {
        "model__C": [0.001, 0.01, 0.1, 1, 10, 100],
        "model__l1_ratio": [0.0, 1.0],
        "model__class_weight": [None, "balanced"],
    },
    "Random forest": {
        "model__n_estimators": [200, 400],
        "model__max_depth": [None, 8, 12, 16, 24],
        "model__min_samples_leaf": [1, 3, 5, 10, 20],
        "model__max_features": ["sqrt", 0.3, 0.5],
        "model__class_weight": [None, "balanced_subsample"],
    },
    "Gradient boosting": {
        "model__learning_rate": [0.02, 0.05, 0.1, 0.2],
        "model__max_iter": [200, 400, 800],
        "model__max_leaf_nodes": [7, 15, 31, 63],
        "model__min_samples_leaf": [20, 50, 100, 200],
        "model__l2_regularization": [0.0, 1.0, 10.0],
        "model__class_weight": [None, "balanced"],
    },
}
N_RANDOM_ITER = {"Random forest": 20, "Gradient boosting": 30}
SCORING = ["accuracy", "precision", "recall", "f1", "roc_auc", "average_precision"]


class ModelTrainer:
    """Responsibility: build, tune and fit models, and choose the decision threshold.

    It never sees the test set: every method takes training rows only.
    """

    def __init__(self, random_state=config.RANDOM_STATE, n_splits=5, min_recall=0.60):
        self._random_state = random_state
        self._n_splits = n_splits
        self._min_recall = min_recall
        self._search_results = {}          # model name -> summary dict

    @property
    def min_recall(self):
        return self._min_recall

    @property
    def search_results(self):
        return dict(self._search_results)

    # ------------------------------------------------------------ building blocks
    def cv_folds(self, X, y):
        """The same 5 stratified folds for every model (fair comparison)."""
        splitter = StratifiedKFold(n_splits=self._n_splits, shuffle=True,
                                   random_state=self._random_state)
        return list(splitter.split(X, y))

    def candidates(self):
        """Three model families: linear, bagged trees, boosted trees."""
        rs = self._random_state
        return {
            "Logistic regression": make_pipeline(
                LogisticRegression(max_iter=2000, solver="liblinear"), rs),
            "Random forest": make_pipeline(
                RandomForestClassifier(n_jobs=-1, random_state=rs), rs),
            "Gradient boosting": make_pipeline(
                HistGradientBoostingClassifier(random_state=rs), rs),
        }

    def build_selected(self, params):
        """The chosen model (gradient boosting) with the tuned parameters."""
        model = HistGradientBoostingClassifier(random_state=self._random_state, **params)
        return make_pipeline(model, self._random_state)

    # ------------------------------------------------------------ tuning (optional, slow)
    def search(self, X, y):
        """Tune every candidate with CV (about 8 minutes). Returns name -> summary."""
        folds = self.cv_folds(X, y)
        for name, pipeline in self.candidates().items():
            common = dict(scoring=SCORING, refit="average_precision", cv=folds, n_jobs=-1)
            if name in N_RANDOM_ITER:
                search = RandomizedSearchCV(pipeline, SEARCH_SPACES[name],
                                            n_iter=N_RANDOM_ITER[name],
                                            random_state=self._random_state, **common)
            else:
                search = GridSearchCV(pipeline, SEARCH_SPACES[name], **common)
            search.fit(X, y)
            best = search.best_index_
            self._search_results[name] = {
                "best_params": {k.replace("model__", ""): v
                                for k, v in search.best_params_.items()},
                "cv_pr_auc": float(search.cv_results_["mean_test_average_precision"][best]),
                "cv_f1": float(search.cv_results_["mean_test_f1"][best]),
            }
        return self.search_results

    # ------------------------------------------------------------ threshold and final fit
    def choose_threshold(self, pipeline, X, y):
        """Best F1 among thresholds with recall >= min_recall, on out-of-fold scores.

        Out-of-fold means every training row is scored by a model that did not
        train on it, so the test set is never needed to set the threshold.
        """
        scores = cross_val_predict(clone(pipeline), X, y, cv=self.cv_folds(X, y),
                                   method="predict_proba", n_jobs=-1)[:, 1]
        precision, recall, thresholds = precision_recall_curve(y, scores)
        precision, recall = precision[:-1], recall[:-1]
        f1 = 2 * precision * recall / (precision + recall + 1e-12)
        allowed = recall >= self._min_recall
        best = int(np.argmax(np.where(allowed, f1, -1)))
        return float(thresholds[best])

    @staticmethod
    def fit_final(pipeline, X, y, threshold):
        """Fit on all training rows and wrap with the fixed decision threshold."""
        model = FixedThresholdClassifier(clone(pipeline), threshold=threshold)
        return model.fit(X, y)

    @staticmethod
    def save(model, path):
        """Pickle the model. Refuses to overwrite the approved final model."""
        path = Path(path)
        if path.resolve() == config.MODEL_PATH.resolve():
            raise PermissionError("Refusing to overwrite models/final_model.pkl; "
                                  "write to another path and replace it by hand.")
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as file:
            pickle.dump(model, file)
        return path
