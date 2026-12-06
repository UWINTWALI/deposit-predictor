"""AnalyticsPipeline: one object that runs the whole workflow end to end."""
import json
from pathlib import Path

from sklearn.model_selection import train_test_split

from src import config
from src.data_loader import DataLoader
from src.evaluation import Evaluator
from src.models import ModelTrainer
from src.predictor import Predictor
from src.validator import RecordValidator


class AnalyticsPipeline:
    """Responsibility: connect the parts (composition), not do their work.

    raw file -> DataLoader -> split -> ModelTrainer -> Evaluator -> saved model
    new client -> RecordValidator -> Predictor -> result
    Each part can be replaced or tested on its own.
    """

    def __init__(self, loader=None, validator=None, trainer=None):
        self._loader = loader or DataLoader()
        self._validator = validator or RecordValidator()
        self._trainer = trainer or ModelTrainer()
        self._predictor = None

    @property
    def trainer(self):
        return self._trainer

    def prepare_data(self):
        """Load the raw file and make the same stratified 80/20 split as the notebook."""
        frame = self._loader.to_dataframe(drop_leaky=True)
        X = frame[list(config.FEATURES)]
        y = frame[config.TARGET]
        return train_test_split(X, y, test_size=config.TEST_SIZE, stratify=y,
                                random_state=config.RANDOM_STATE)

    def train(self, output_path, params=None, search=False):
        """Fit the selected model, choose its threshold, test it once and save it.

        params: gradient-boosting parameters; default = those in model_metadata.json.
        search: also re-run the full CV tuning of all three families (slow).
        """
        X_train, X_test, y_train, y_test = self.prepare_data()
        if params is None:
            with open(config.METADATA_PATH, encoding="utf-8") as file:
                params = json.load(file)["best_params"]

        search_results = self._trainer.search(X_train, y_train) if search else {}
        selected = self._trainer.build_selected(params)
        threshold = self._trainer.choose_threshold(selected, X_train, y_train)
        model = self._trainer.fit_final(selected, X_train, y_train, threshold)

        # the test set is used here, once, after every choice has been made
        evaluator = Evaluator(threshold)
        test_report = evaluator.evaluate(y_test, model.predict_proba(X_test)[:, 1])
        saved_to = self._trainer.save(model, output_path)
        return {
            "saved_to": str(saved_to),
            "n_train": int(len(y_train)), "n_test": int(len(y_test)),
            "params": params, "threshold": round(threshold, 4),
            "n_trees": int(model.estimator_.named_steps["model"].n_iter_),
            "test": test_report, "search": search_results,
        }

    def infer(self, records, model_path=config.MODEL_PATH):
        """Score new client records with a saved model (loaded once, then reused)."""
        if self._predictor is None or Path(model_path) != self._predictor.model_path:
            self._predictor = Predictor(model_path, validator=self._validator)
        return self._predictor.predict(records)
