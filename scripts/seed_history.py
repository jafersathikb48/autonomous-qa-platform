"""Seed SYNTHETIC demo history for the dashboard into reports/demo.db."""
import random
from pathlib import Path

from intelligence.store import record

DB = "reports/demo.db"


def main() -> None:
    random.seed(42)
    Path(DB).unlink(missing_ok=True)
    for build in range(30):
        for i in range(12):
            name = f"demo::test_{i:02d}"
            flaky = i in (3, 7) and random.random() < 0.4
            broken = i == 9 and build > 24
            error = ("TimeoutException waiting for element" if flaky
                     else "AssertionError assert total price wrong" if broken else "")
            record(name, "failed" if error else "passed", random.uniform(0.2, 1 + i / 3), error,
                   revision=f"rev{build // 5}", db=DB)
    print("seeded", DB)


if __name__ == "__main__":
    main()
