"""Build models/model_report.json (numbers for the app's "Model metrics" page)
from the analysis results in ../reports/report_numbers.json.

    python tools/build_model_report.py

Run it again only if the report numbers are recomputed. No number is typed by
hand: everything is copied or rounded from the source file.
"""
import json
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
SOURCE = APP_DIR.parent / "reports" / "report_numbers.json"
TARGET = APP_DIR / "models" / "model_report.json"


def r(value, digits=8):   # keep precision: the page rounds to 3 (no double rounding)
    return round(float(value), digits)


def band_label(interval):
    """'(-0.001, 0.05]' -> '0.000-0.050' (scores cannot be below 0)."""
    low, high = (max(0.0, float(x)) for x in interval.strip("([])").split(","))
    return f"{low:.3f}-{high:.3f}"


def main():
    src = json.loads(SOURCE.read_text(encoding="utf-8"))
    test = src["test"]
    report = {
        "source": "reports/report_numbers.json (computed 5 Dec 2026)",
        "base_rate": r(src["base_rate"]),
        "n_train": src["n_train"],
        "n_test": test["n"], "n_test_positive": test["pos"],
        "cv_models": [
            {"model": m["model"], "pr_auc": r(m["pr_auc"]), "pr_auc_sd": r(m["pr_auc_sd"] if "pr_auc_sd" in m else m["pr_sd"]),
             "roc_auc": r(m["roc_auc"]), "top20": r(m["top20"]), "fit_seconds": r(m["fit_s"], 1),
             "selected": m["model"] == "Gradient boosting (tuned)"}
            for m in src["cv"]
        ],
        "thresholds": {
            key: {"threshold": r(test[key]["threshold"]),
                  "confusion_matrix": dict(zip(["tn", "fp", "fn", "tp"],
                                               [v for row in test[key]["cm"] for v in row])),
                  **{k: r(test[key][k]) for k in ("accuracy", "precision", "recall", "f1", "flagged")}}
            for key in ("default", "chosen")
        },
        "gain": [{"top_share": int(k), "reach": r(v["reach"]), "hit_rate": r(v["hit"])}
                 for k, v in test["gain"].items()],
        "score_bands": [{"band": band_label(b["band"]), "clients": b["n"], "subscribed": r(b["rate"])}
                        for b in test["bands"]],
        "time_blocks": [{"block": t["block"], "clients": t["n"], "rate": r(t["rate"]),
                         "roc_auc": r(t["roc"]), "pr_auc": r(t["pr"])} for t in test["time"]],
        "threshold_table": [{k: r(v) for k, v in row.items()} for row in src["thr_table"]],
    }
    TARGET.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Written", TARGET)


if __name__ == "__main__":
    main()
