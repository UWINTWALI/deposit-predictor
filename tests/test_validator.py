"""Tests for our own classes: RecordValidator, the FieldRule family and DataLoader."""
import pytest

from src import config
from src.data_loader import DataLoader, DataValidationError
from src.validator import (CategoricalRule, FieldRule, ForbiddenRule,
                           NumericRule, RecordValidator)

VALID_CLIENT = {
    "age": 35, "job": "management", "marital": "married", "education": "tertiary",
    "default": "no", "balance": 1200, "housing": "yes", "loan": "no",
    "contact": "cellular", "day": 15, "month": "may", "campaign": 2,
    "pdays": -1, "previous": 0, "poutcome": "unknown",
}


def test_valid_client_is_accepted():
    validator = RecordValidator()
    assert validator.validate(VALID_CLIENT) == []
    assert validator.is_valid(VALID_CLIENT)


def test_all_errors_are_reported_together():
    bad = dict(VALID_CLIENT, age=-5, month="May", duration=300)
    del bad["job"]
    fields = {issue.field for issue in RecordValidator().validate(bad)}
    assert fields == {"age", "month", "duration", "job"}


def test_duration_is_rejected_as_leakage():
    issues = RecordValidator().validate(dict(VALID_CLIENT, duration=120))
    assert len(issues) == 1 and "leakage" in issues[0].error


def test_unknown_field_and_wrong_types_are_rejected():
    issues = RecordValidator().validate(dict(VALID_CLIENT, age="35", nickname="x", loan=True))
    assert {i.field for i in issues} == {"age", "nickname", "loan"}


def test_pdays_accepts_code_minus_one_but_not_zero():
    rule = NumericRule("pdays", 1, 871, special_values={-1})
    assert rule.check(-1) is None
    assert rule.check(200) is None
    assert rule.check(0) is not None
    assert rule.check(12.5) == "must be a whole number"


def test_rules_are_polymorphic():
    rules = [NumericRule("age", 18, 95), CategoricalRule("loan", {"no", "yes"}),
             ForbiddenRule("duration", "leakage")]
    values = [40, "no", 100]
    results = [rule.check(value) for rule, value in zip(rules, values)]
    assert all(isinstance(rule, FieldRule) for rule in rules)
    assert results[:2] == [None, None] and results[2] is not None


def test_validator_rules_are_read_only():
    validator = RecordValidator()
    with pytest.raises(TypeError):
        validator.rules["age"] = None


def test_config_feature_order_matches_saved_model():
    assert len(config.FEATURES) == 15
    assert config.FEATURES[:3] == ("age", "job", "marital")
    assert "duration" not in config.FEATURES


def test_loader_rejects_wrong_header(tmp_path):
    bad_file = tmp_path / "bad.csv"
    bad_file.write_text("a;b;c\n1;2;3\n", encoding="utf-8")
    with pytest.raises(DataValidationError):
        DataLoader(bad_file).load_records()


def test_loader_rejects_missing_file(tmp_path):
    with pytest.raises(DataValidationError):
        DataLoader(tmp_path / "missing.csv").load_records()


def test_loader_counts_bad_rows_and_levels(tmp_path):
    header = ";".join(config.RAW_HEADER)
    good = "30;admin.;single;secondary;no;100;yes;no;cellular;5;may;90;1;-1;0;unknown;no"
    short = "30;admin.;single"
    not_int = good.replace("30;", "thirty;", 1)
    path = tmp_path / "mini.csv"
    path.write_text("\n".join([header, good, short, not_int, good]) + "\n", encoding="utf-8")
    loader = DataLoader(path)
    records = loader.load_records()
    assert loader.n_rows == 2 and records[0]["age"] == 30
    assert loader.problems == {"wrong number of fields": 1, "not an integer": 1}
    assert loader.level_counts["job"]["admin."] == 2
    frame = loader.to_dataframe()
    assert "duration" not in frame.columns and frame["y"].tolist() == [0, 0]


@pytest.mark.skipif(not config.RAW_CSV.exists(), reason="raw data not present")
def test_loader_reads_full_raw_file():
    loader = DataLoader()
    loader.load_records()
    assert loader.n_rows == 45_211 and loader.problems == {}
    assert loader.level_counts["y"]["yes"] == 5_289
