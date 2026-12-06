"""The preprocessing step of the model pipeline (same as notebook cell 93).

Every transform here LEARNS something from data (means, quantiles, medians,
category lists). It is therefore only ever used inside a Pipeline, so that
cross-validation refits it on the training folds and the test rows are never
seen. Fitting it on the full file first would leak test information.
"""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (OneHotEncoder, QuantileTransformer,
                                   RobustScaler, StandardScaler)

from src import config

PLAIN_NUMERIC = ["age", "day"]                       # roughly symmetric
SKEWED_FEATURES = ["balance", "campaign", "previous"]  # very long right tails
PDAYS_FEATURE = ["pdays"]                            # -1 is a code, not a number
CATEGORICAL_FEATURES = list(config.CATEGORICAL_FEATURES)


def build_preprocessor(random_state=config.RANDOM_STATE):
    """ColumnTransformer that turns the 15 raw client columns into 51 model inputs."""
    pdays_steps = Pipeline([
        # -1 means never contacted: impute the median and keep a flag column
        ("code_to_missing", SimpleImputer(missing_values=config.PDAYS_NEVER,
                                          strategy="median", add_indicator=True)),
        ("scale", RobustScaler()),
    ])
    skewed_steps = QuantileTransformer(output_distribution="normal",
                                       n_quantiles=1000, random_state=random_state)
    return ColumnTransformer([
        ("plain", StandardScaler(), PLAIN_NUMERIC),
        ("skewed", skewed_steps, SKEWED_FEATURES),
        ("pdays", pdays_steps, PDAYS_FEATURE),
        ("categories", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
         CATEGORICAL_FEATURES),
    ])


def make_pipeline(estimator, random_state=config.RANDOM_STATE):
    """Preprocessing + model in one object, so CV refits everything inside each fold."""
    return Pipeline([("prep", build_preprocessor(random_state)), ("model", estimator)])
