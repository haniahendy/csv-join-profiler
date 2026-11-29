"""Two-table join-key analysis."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

from .profile import ColumnProfile, profile_column


@dataclass
class JoinReport:
    left_name: str
    right_name: str
    key_columns: List[str]
    left_rows: int
    right_rows: int
    left_key_nulls: int
    right_key_nulls: int
    matched_left_rows: int
    matched_right_rows: int
    max_fanout: int            # worst right-rows per left key
    avg_fanout: float          # average right-rows per matched left key
    type_mismatch: bool
    left_type: str
    right_type: str
    warnings: List[str] = field(default_factory=list)
    sample_unmatched_left: List[str] = field(default_factory=list)

    @property
    def left_match_rate(self) -> float:
        base = self.left_rows - self.left_key_nulls
        return self.matched_left_rows / base if base else 0.0

    @property
    def right_match_rate(self) -> float:
        base = self.right_rows - self.right_key_nulls
        return self.matched_right_rows / base if base else 0.0

    @property
    def estimated_join_rows(self) -> int:
        """Rows an inner join would produce."""
        return self._est

    _est: int = 0


def _key(values: Sequence[str], cols: Sequence[int]) -> Tuple[str, ...]:
    return tuple(values[c] for c in cols)


def check_join(left_rows: List[Dict[str, str]],
               right_rows: List[Dict[str, str]],
               key_columns: List[str],
               left_name: str = "left",
               right_name: str = "right") -> JoinReport:
    """Profile the join of two row sets on shared key columns."""
    if not key_columns:
        raise ValueError("at least one key column is required")
    for name, rows in ((left_name, left_rows), (right_name, right_rows)):
        if rows:
            missing = [c for c in key_columns if c not in rows[0]]
            if missing:
                raise ValueError(f"{name} table missing key columns {missing}")

    left_keys = [_key(r, key_columns) for r in
                 ([r for r in left_rows])] if left_rows else []
    right_keys = [_key(r, key_columns) for r in right_rows] if right_rows else []

    left_null = sum(1 for k in left_keys if any(v == "" for v in k))
    right_null = sum(1 for k in right_keys if any(v == "" for v in k))
    left_valid = [k for k in left_keys if all(v != "" for v in k)]
    right_valid = [k for k in right_keys if all(v != "" for v in k)]

    right_counter = Counter(right_valid)
    right_key_set = set(right_valid)
    left_key_set = set(left_valid)

    matched_left = sum(1 for k in left_valid if k in right_key_set)
    matched_right = sum(1 for k in right_valid if k in left_key_set)
    fanouts = [right_counter[k] for k in left_valid if k in right_key_set]
    max_fanout = max(fanouts) if fanouts else 0
    avg_fanout = sum(fanouts) / len(fanouts) if fanouts else 0.0
    est = sum(right_counter[k] for k in left_valid)

    unmatched_left = [k for k in dict.fromkeys(left_valid)
                      if k not in right_key_set]
    sample = ["|".join(k) for k in unmatched_left[:5]]

    # Type agreement per key column across both tables.
    type_mismatch = False
    left_types, right_types = [], []
    for col in key_columns:
        lp: ColumnProfile = profile_column(col, [r[col] for r in left_rows])
        rp: ColumnProfile = profile_column(col, [r[col] for r in right_rows])
        left_types.append(lp.guessed_type)
        right_types.append(rp.guessed_type)
        numeric = {"int", "float"}
        pair = {lp.guessed_type, rp.guessed_type}
        if pair and not pair <= numeric and lp.guessed_type != rp.guessed_type:
            type_mismatch = True

    report = JoinReport(
        left_name=left_name, right_name=right_name,
        key_columns=list(key_columns),
        left_rows=len(left_rows), right_rows=len(right_rows),
        left_key_nulls=left_null, right_key_nulls=right_null,
        matched_left_rows=matched_left, matched_right_rows=matched_right,
        max_fanout=max_fanout, avg_fanout=round(avg_fanout, 4),
        type_mismatch=type_mismatch,
        left_type=",".join(left_types), right_type=",".join(right_types),
        sample_unmatched_left=sample,
    )
    object.__setattr__(report, "_est", est)

    if type_mismatch:
        report.warnings.append(
            f"key type mismatch: {report.left_type} vs {report.right_type} "
            f"- joins may silently miss matches")
    if max_fanout > 100:
        report.warnings.append(
            f"max fan-out {max_fanout}: one left key expands to "
            f"{max_fanout} rows - check for a many-to-many surprise")
    if left_rows and report.left_match_rate < 0.5:
        report.warnings.append(
            f"only {report.left_match_rate:.0%} of left keys match - "
            f"an inner join would drop most of {left_name}")
    if left_null or right_null:
        report.warnings.append(
            f"null keys: {left_null} left, {right_null} right - "
            f"nulls never match and drop out of inner joins")
    return report
