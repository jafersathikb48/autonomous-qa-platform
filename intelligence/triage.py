"""Group failures by a normalised error signature and summarise each cluster."""
import re
from contextlib import closing

from intelligence.classifier import FailureClassifier
from intelligence.store import DEFAULT_DB, connect


def signature(error: str) -> str:
    lines = error.strip().splitlines()
    text = lines[-1] if lines else "unknown"
    text = re.sub(r"https?://\S+", "<url>", text)
    # File paths differ per machine and checkout; drop them so equal failures cluster together.
    text = re.sub(r"(?:[A-Za-z]:)?(?:[\\/][^\\/\s:'\"]+)+[\\/]?", "<path>", text)
    text = re.sub(r"'[^']*'|\"[^\"]*\"", "<str>", text)
    return re.sub(r"\d+", "<n>", text)[:200]


def summarize_failures(db: str = DEFAULT_DB) -> list[dict]:
    with closing(connect(db)) as conn:
        rows = conn.execute("SELECT test, error FROM runs WHERE outcome = 'failed'").fetchall()
    clusters: dict[str, list[str]] = {}
    for test, error in rows:
        clusters.setdefault(signature(error), []).append(test)
    classifier = FailureClassifier()
    out = []
    for key, tests in sorted(clusters.items(), key=lambda kv: -len(kv[1])):
        verdict = classifier.classify(key)
        out.append({"signature": key, "failures": len(tests), "tests": sorted(set(tests)),
                    **verdict, "summary": f"{len(tests)} failure(s) across {len(set(tests))} "
                    f"test(s); likely {verdict['cause']}: {key}"})
    return out
