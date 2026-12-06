"""Read the raw Bank Marketing file with core Python (csv module) and check it."""
import csv
from collections import Counter
from pathlib import Path

import pandas as pd

from src import config


class DataValidationError(Exception):
    """Raised when the raw file is missing or does not have the expected structure."""


class DataLoader:
    """Responsibility: turn the raw CSV file into clean records and a DataFrame.

    It checks the file structure (header, number of fields, integer columns),
    counts category levels with a Counter, and keeps a log of skipped rows.
    It does not decide whether a value is plausible; that is RecordValidator's job.
    """

    def __init__(self, path=config.RAW_CSV, delimiter=config.RAW_DELIMITER,
                 expected_header=config.RAW_HEADER):
        self._path = Path(path)
        self._delimiter = delimiter
        self._expected_header = tuple(expected_header)
        self._records = []                  # list of dicts, one per valid row
        self._level_counts = {}             # column -> Counter of its levels
        self._problems = Counter()          # problem type -> number of rows

    # ------------------------------------------------------------ read-only views
    @property
    def path(self):
        return self._path

    @property
    def n_rows(self):
        return len(self._records)

    @property
    def problems(self):
        """Copy of the problem counts, so callers cannot change the log."""
        return dict(self._problems)

    @property
    def level_counts(self):
        return {column: Counter(counts) for column, counts in self._level_counts.items()}

    # ------------------------------------------------------------ main work
    def load_records(self):
        """Read every row, convert integer columns and count category levels.

        Returns a list of dicts. Rows with the wrong number of fields or a
        non-integer number are skipped and counted in `problems`.
        """
        if not self._path.is_file():
            raise DataValidationError(f"Data file not found: {self._path}")

        integer_columns = set(config.NUMERIC_FEATURES) | {"duration"}
        self._records, self._problems = [], Counter()
        self._level_counts = {c: Counter() for c in self._expected_header
                              if c not in integer_columns}

        try:
            with open(self._path, newline="", encoding="utf-8") as file:
                reader = csv.reader(file, delimiter=self._delimiter)
                header = tuple(name.strip().strip('"') for name in next(reader, ()))
                if header != self._expected_header:
                    raise DataValidationError(
                        f"Unexpected header in {self._path.name}: {header}")

                for row in reader:
                    if len(row) != len(header):
                        self._problems["wrong number of fields"] += 1
                        continue
                    record = dict(zip(header, (value.strip().strip('"') for value in row)))
                    try:
                        for column in integer_columns & record.keys():
                            record[column] = int(record[column])
                    except ValueError:
                        self._problems["not an integer"] += 1
                        continue
                    for column, counts in self._level_counts.items():
                        counts[record[column]] += 1
                    self._records.append(record)
        except UnicodeDecodeError as error:
            raise DataValidationError(f"File is not valid UTF-8 text: {error}") from error

        return self._records

    def to_dataframe(self, drop_leaky=True):
        """Return the records as a DataFrame with y as 0/1.

        drop_leaky=True removes `duration` (only known after the call).
        """
        if not self._records:
            self.load_records()
        frame = pd.DataFrame(self._records, columns=list(self._expected_header))
        if drop_leaky:
            frame = frame.drop(columns=[c for c in config.LEAKY_COLUMNS if c in frame])
        frame[config.TARGET] = (frame[config.TARGET] == "yes").astype(int)
        return frame
