"""One command to reproduce training and inference.

    python run.py                 retrain the selected model -> models/retrained_model.pkl,
                                  evaluate once on the test set, compare with the metadata,
                                  then score 3 sample clients
    python run.py --search        same, but first re-run the CV tuning of all 3 families (~8 min)
    python run.py --infer-only    load models/final_model.pkl and score 3 sample clients

The approved model models/final_model.pkl is never overwritten by this script.
"""
import argparse
import json
import sys
from pathlib import Path

from src import config
from src.pipeline import AnalyticsPipeline
from src.samples import SAMPLE_CLIENTS

TOLERANCE = 0.002
CHECKED_METRICS = ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc")


def print_predictions(pipeline, model_path):
    print(f"\nPredictions for 3 sample clients ({model_path.name}):")
    for client, result in zip(SAMPLE_CLIENTS, pipeline.infer(SAMPLE_CLIENTS, model_path)):
        print(f"  age {client['age']:>2}, {client['job']:<12} poutcome={client['poutcome']:<8}"
              f" -> p={result['probability']:.3f}  {result['decision']}")


def compare_with_metadata(report):
    """Return True when every test metric is within TOLERANCE of the saved metadata."""
    with open(config.METADATA_PATH, encoding="utf-8") as file:
        expected = json.load(file)["test_metrics"]
    ok = True
    print(f"\n{'metric':<10}{'retrained':>10}{'metadata':>10}{'diff':>9}")
    for name in CHECKED_METRICS:
        diff = report["test"][name] - expected[name]
        ok &= abs(diff) <= TOLERANCE
        print(f"{name:<10}{report['test'][name]:>10.4f}{expected[name]:>10.4f}{diff:>+9.4f}")
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--infer-only", action="store_true")
    parser.add_argument("--search", action="store_true")
    parser.add_argument("--output", default=str(config.MODELS_DIR / "retrained_model.pkl"))
    args = parser.parse_args()

    pipeline = AnalyticsPipeline()
    if args.infer_only:
        print_predictions(pipeline, config.MODEL_PATH)
        return 0

    print("Training the selected model (gradient boosting, metadata parameters)...")
    report = pipeline.train(args.output, search=args.search)
    for name, summary in report["search"].items():
        print(f"  CV {name:<20} PR-AUC {summary['cv_pr_auc']:.4f}  {summary['best_params']}")
    print(f"Rows: train {report['n_train']:,}, test {report['n_test']:,}; "
          f"trees fitted {report['n_trees']}; threshold {report['threshold']}")
    print(f"Confusion matrix (test): {report['test']['confusion_matrix']}")
    print(f"Gain (test): {report['test']['gain']}")
    ok = compare_with_metadata(report)
    print("\nReproduction check:", "PASS" if ok else f"FAIL (tolerance {TOLERANCE})")
    print("Saved to", report["saved_to"])
    print_predictions(pipeline, Path(args.output))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
