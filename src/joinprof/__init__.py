"""Join-key profiler for CSV tables.

Before joining two tables, answers what the join will actually do: how
many keys match in each direction, how null keys behave, how bad the
fan-out is, and whether the key types even agree. Cheaper to learn here
than from a quietly 40x-larger dataframe downstream.
"""

from .profile import ColumnProfile, profile_column
from .joincheck import JoinReport, check_join

__all__ = ["ColumnProfile", "JoinReport", "check_join", "profile_column"]

__version__ = "0.1.0"
