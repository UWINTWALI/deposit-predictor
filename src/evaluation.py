"""Model evaluation: classification metrics, confusion matrix and gain table."""
import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)


class Evaluator:
    """Responsibility: score predictions against true labels at a given threshold."""

    def __init__(self, threshold):
        self._threshold = float(threshold)
        self._last_report = None

    @property
    def threshold(self):
        return self._threshold

    @property
    def last_report(self):
        return None if self._last_report is None else dict(self._last_report)

    def evaluate(self, y_true, probabilities):
        """All metrics the project asks for, as a dict of plain floats/ints."""
        y_true = np.asarray(y_true)
        probabilities = np.asarray(probabilities)
        y_pred = (probabilities >= self._threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        report = {
            "accuracy": accuracy_score(y_true, y_pred),
            "precision": precision_score(y_true, y_pred, zero_division=0),
            "recall": recall_score(y_true, y_pred),
            "f1": f1_score(y_true, y_pred),
            "roc_auc": roc_auc_score(y_true, probabilities),
            "pr_auc": average_precision_score(y_true, probabilities),
        }
        report = {name: round(float(value), 4) for name, value in report.items()}
        report["confusion_matrix"] = {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}
        report["gain"] = self.gain_table(y_true, probabilities)
        self._last_report = report
        return report

    @staticmethod
    def gain_table(y_true, probabilities, shares=(0.10, 0.20, 0.30)):
        """Share of all subscribers reached when calling the top x% of scores."""
        order = np.argsort(-np.asarray(probabilities), kind="stable")
        y_sorted = np.asarray(y_true)[order]
        total = y_sorted.sum()
        table = {}
        for share in shares:
            k = int(share * len(y_sorted))
            table[f"top_{int(share * 100)}pct"] = round(float(y_sorted[:k].sum() / total), 4)
        return table
