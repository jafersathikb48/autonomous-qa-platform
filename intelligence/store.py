"""SQLite history of test runs and statistical flakiness detection."""
import math
import os
import sqlite3
from contextlib import closing
from itertools import pairwise
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # QA_DB may come from .env, as documented
DEFAULT_DB = os.getenv("QA_DB", "reports/history.db")


def connect(db: str = DEFAULT_DB) -> sqlite3.Connection:
    Path(db).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db, timeout=30)
    conn.execute("CREATE TABLE IF NOT EXISTS runs (test TEXT, outcome TEXT, duration REAL, "
                 "error TEXT, revision TEXT, ts TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_runs_test ON runs (test)")
    return conn


def record(test: str, outcome: str, duration: float, error: str = "", revision: str = "local",
           db: str = DEFAULT_DB) -> None:
    with closing(connect(db)) as conn, conn:
        conn.execute("INSERT INTO runs (test, outcome, duration, error, revision) "
                     "VALUES (?, ?, ?, ?, ?)", (test, outcome, duration, error, revision))


def wilson_lower(successes: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    p = successes / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / (1 + z * z / n)


def flaky_tests(db: str = DEFAULT_DB, min_runs: int = 5, threshold: float = 0.1) -> list[dict]:
    """Flaky = outcome flips between runs of the SAME revision, so code changes don't count.

    Only passed and failed runs are compared; skipped runs say nothing about stability.
    """
    with closing(connect(db)) as conn:
        rows = conn.execute("SELECT test, revision, outcome FROM runs "
                            "WHERE outcome IN ('passed', 'failed') ORDER BY rowid").fetchall()
    series: dict[tuple[str, str], list[str]] = {}
    for test, revision, outcome in rows:
        series.setdefault((test, revision), []).append(outcome)
    totals: dict[str, list[int]] = {}  # test -> [flips, comparisons, runs]
    for (test, _), outcomes in series.items():
        entry = totals.setdefault(test, [0, 0, 0])
        entry[0] += sum(a != b for a, b in pairwise(outcomes))
        entry[1] += len(outcomes) - 1
        entry[2] += len(outcomes)
    found = [{"test": t, "flip_rate": round(f / n, 3),
              "confidence_floor": round(wilson_lower(f, n), 3)}
             for t, (f, n, runs) in totals.items()
             if runs >= min_runs and n > 0 and wilson_lower(f, n) > threshold]
    return sorted(found, key=lambda r: -r["confidence_floor"])
