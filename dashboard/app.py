import json
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from intelligence.store import DEFAULT_DB, connect, flaky_tests  # noqa: E402
from intelligence.triage import summarize_failures  # noqa: E402

st.set_page_config(page_title="Quality dashboard", layout="wide")
st.title("Quality dashboard")
demo = st.sidebar.checkbox("Use synthetic demo data", value=Path("reports/demo.db").exists())
db = "reports/demo.db" if demo else DEFAULT_DB
if demo:
    st.warning("Showing SYNTHETIC seeded data.")
with closing(connect(db)) as conn:
    runs = pd.read_sql("SELECT * FROM runs", conn)
if runs.empty:
    st.info("No runs yet.")
    st.stop()
runs["passed"] = runs["outcome"] == "passed"
st.subheader("Pass rate by revision")
st.line_chart(runs.groupby("revision", sort=False)["passed"].mean())
st.subheader("Flaky tests")
st.dataframe(pd.DataFrame(flaky_tests(db)))
st.subheader("Slowest tests (mean seconds)")
st.bar_chart(runs.groupby("test")["duration"].mean().nlargest(10))
st.subheader("Failure clusters")
st.dataframe(pd.DataFrame(summarize_failures(db)))
for title, path in (("Mutation score", "reports/mutation.json"),
                    ("Accessibility issues", "reports/a11y.json")):
    st.subheader(title)
    st.write(json.loads(Path(path).read_text()) if Path(path).exists() else "Not generated yet.")
st.subheader("Heal events")
heals = Path("reports/heals.jsonl")
st.write([json.loads(x) for x in heals.read_text().splitlines()] if heals.exists()
         else "No heal events logged.")
