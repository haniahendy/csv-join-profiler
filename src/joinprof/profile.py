"""Single-column profiling."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class ColumnProfile:
    name: str
    rows: int
    nulls: int
    distinct: int
    guessed_type: str          # "int", "float", or "str"
    numeric_min: Optional[float] = None
    numeric_max: Optional[float] = None

    @property
    def null_rate(self) -> float:
        return self.nulls / self.rows if self.rows else 0.0

    @property
    def uniqueness(self) -> float:
        """distinct non-null / non-null rows; 1.0 means a candidate key."""
        non_null = self.rows - self.nulls
        return self.distinct / non_null if non_null else 0.0


def _guess_type(values: List[str]) -> str:
    saw_float = False
    for v in values:
        try:
            int(v)
            continue
        except ValueError:
            pass
        try:
            float(v)
            saw_float = True
            continue
        except ValueError:
            return "str"
    return "float" if saw_float else "int"


def profile_column(name: str, raw_values: List[str]) -> ColumnProfile:
    """Profile one column; empty strings count as nulls."""
    rows = len(raw_values)
    non_null = [v for v in raw_values if v != ""]
    distinct = len(set(non_null))
    guessed = _guess_type(non_null) if non_null else "str"
    numeric_min = numeric_max = None
    if guessed in ("int", "float") and non_null:
        numbers = [float(v) for v in non_null]
        numeric_min, numeric_max = min(numbers), max(numbers)
    return ColumnProfile(name=name, rows=rows, nulls=rows - len(non_null),
                         distinct=distinct, guessed_type=guessed,
                         numeric_min=numeric_min, numeric_max=numeric_max)
