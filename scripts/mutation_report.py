"""Usage: python -m scripts.mutation_report KILLED TOTAL"""
import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    try:
        killed, total = int(argv[0]), int(argv[1])
    except (IndexError, ValueError):
        print(__doc__)
        return 2
    if total <= 0 or not 0 <= killed <= total:
        print("TOTAL must be positive and KILLED must be between 0 and TOTAL.")
        return 2
    Path("reports").mkdir(exist_ok=True)
    result = {"killed": killed, "total": total, "score_pct": round(100 * killed / total, 1)}
    Path("reports/mutation.json").write_text(json.dumps(result), encoding="utf-8")
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
