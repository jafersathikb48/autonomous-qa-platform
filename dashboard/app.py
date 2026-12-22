import json
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from intelligence.store import DEFAULT_DB, connect, flaky_tests  # noqa: E402
from intelligence.triage import summarize_failures  # noqa: E402


def read_json(path: str):
    """Return parsed JSON from a report file, or a short message when it is missing or invalid."""
    file = Path(path)
    if not file.exists():
        return "Not generated yet."
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return f"{path} is not valid JSON."


st.set_page_config(page_title="Quality dashboard", layout="wide")
st.title("Quality dashboard")
db = DEFAULT_DB
st.caption(f"Run history recorded by pytest in {db}")
with closing(connect(db)) as conn:
    runs = pd.read_sql("SELECT * FROM runs", conn)
if runs.empty:
    st.info("No runs recorded yet. Run any pytest suite, then reload this page.")
    st.stop()
runs["passed"] = runs["outcome"] == "passed"
runs["name"] = runs["test"].str.split("::").str[-1]
left, middle, right = st.columns(3)
left.metric("Recorded results", len(runs))
middle.metric("Revisions", runs["revision"].nunique())
right.metric("Pass rate", f"{runs['passed'].mean():.1%}")
st.subheader("Pass rate by revision")
st.bar_chart(runs.groupby("revision", sort=False)["passed"].mean(), y_label="pass rate")
st.subheader("Flaky tests")
flaky = flaky_tests(db)
if flaky:
    st.dataframe(pd.DataFrame(flaky))
else:
    st.success("No flaky tests: no outcome flips between runs of the same revision.")
st.subheader("Slowest tests (mean seconds)")
st.bar_chart(runs.groupby("name")["duration"].mean().nlargest(10), horizontal=True,
             x_label="seconds", y_label="")
st.subheader("Failure clusters")
clusters = summarize_failures(db)
if clusters:
    st.dataframe(pd.DataFrame(clusters)[["failures", "cause", "confidence", "signature", "tests"]])
else:
    st.success("No failures recorded.")
for title, path in (("Mutation score", "reports/mutation.json"),
                    ("Accessibility issues", "reports/a11y.json")):
    st.subheader(title)
    data = read_json(path)
    if isinstance(data, list) and data and all(isinstance(row, dict) for row in data):
        st.dataframe(pd.DataFrame(data), hide_index=True)
    elif isinstance(data, dict):
        st.dataframe(pd.DataFrame([data]), hide_index=True)
    elif data == []:
        st.success("No issues reported.")
    else:
        st.write(data)
st.subheader("Heal events")
heals = Path("reports/heals.jsonl")
st.write([json.loads(x) for x in heals.read_text(encoding="utf-8").splitlines() if x.strip()]
         if heals.exists() else "No heal events logged.")
