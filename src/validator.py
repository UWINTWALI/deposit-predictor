"""Business-rule validation of one client record before it reaches the model.

Design: each field has a FieldRule object. The three rule types share one
method, check(value), so RecordValidator can loop over them without knowing
which type each one is (polymorphism). Adding a new kind of rule means adding
one small class, not editing the validator.
"""
from abc import ABC, abstractmethod
from types import MappingProxyType
from typing import NamedTuple

from src import config


class Issue(NamedTuple):
    """One validation problem: which field, and what is wrong, in plain words."""
    field: str
    error: str


class FieldRule(ABC):
    """Base class: one rule for one field. Subclasses implement check()."""

    def __init__(self, name):
        self._name = name

    @property
    def name(self):
        return self._name

    @abstractmethod
    def check(self, value):
        """Return an error message, or None when the value is acceptable."""


class NumericRule(FieldRule):
    """A whole number inside [minimum, maximum], plus optional special codes."""

    def __init__(self, name, minimum, maximum, special_values=frozenset()):
        super().__init__(name)
        self._minimum = minimum
        self._maximum = maximum
        self._special_values = frozenset(special_values)

    def check(self, value):
        # bool is a subclass of int in Python, so exclude it explicitly
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return "must be a whole number"
        if isinstance(value, float) and not value.is_integer():
            return "must be a whole number"
        if value in self._special_values:
            return None
        if not self._minimum <= value <= self._maximum:
            extra = "".join(f" or {v}" for v in sorted(self._special_values))
            return f"must be between {self._minimum} and {self._maximum}{extra}"
        return None


class CategoricalRule(FieldRule):
    """A text value that must be one of a fixed set of levels."""

    def __init__(self, name, levels):
        super().__init__(name)
        self._levels = frozenset(levels)

    @property
    def levels(self):
        return self._levels

    def check(self, value):
        if not isinstance(value, str):
            return "must be text"
        if value not in self._levels:              # O(1) lookup in a frozenset
            return f"'{value}' is not allowed; use one of: {', '.join(sorted(self._levels))}"
        return None


class ForbiddenRule(FieldRule):
    """A field that must never be sent, whatever its value."""

    def __init__(self, name, reason):
        super().__init__(name)
        self._reason = reason

    def check(self, value):
        return f"must not be sent: {self._reason}"


def default_rules():
    """Build the rule for every known field from the values in config."""
    rules = {}
    for name in config.NUMERIC_FEATURES:
        low, high = config.NUMERIC_RANGES[name]
        special = {config.PDAYS_NEVER} if name == "pdays" else set()
        rules[name] = NumericRule(name, low, high, special)
    for name in config.CATEGORICAL_FEATURES:
        rules[name] = CategoricalRule(name, config.LEVELS[name])
    rules["duration"] = ForbiddenRule(
        "duration", "call length is only known after the call (target leakage)")
    return rules


class RecordValidator:
    """Responsibility: decide whether one client record is safe to score.

    It reports ALL problems at once (missing, unknown, forbidden and invalid
    fields), so the user can fix everything in one go.
    """

    def __init__(self, rules=None, required=config.FEATURES):
        # dict: field name -> rule object, for direct lookup by field name
        self._rules = dict(rules) if rules is not None else default_rules()
        self._required = tuple(required)

    @property
    def rules(self):
        """Read-only view, so callers cannot swap a rule after construction."""
        return MappingProxyType(self._rules)

    @property
    def required(self):
        return self._required

    def validate(self, record):
        """Return a list of Issue objects; an empty list means the record is valid."""
        if not isinstance(record, dict):
            return [Issue("record", "must be a JSON object of field: value pairs")]
        issues = []
        for name in self._required:
            if name not in record:
                issues.append(Issue(name, "is required"))
        for name, value in record.items():
            rule = self._rules.get(name)
            if rule is None:
                issues.append(Issue(name, "is not a known field"))
                continue
            message = rule.check(value)
            if message is not None:
                issues.append(Issue(name, message))
        return issues

    def is_valid(self, record):
        return not self.validate(record)
