"""Usage: python -m scripts.mutation_report KILLED TOTAL"""
import json
import sys
from pathlib import Path

killed, total = int(sys.argv[1]), int(sys.argv[2])
Path("reports").mkdir(exist_ok=True)
result = {"killed": killed, "total": total, "score_pct": round(100 * killed / total, 1)}
Path("reports/mutation.json").write_text(json.dumps(result))
print(result)
