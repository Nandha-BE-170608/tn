"""Streamlit dashboard for the CyberTrace AI hackathon prototype."""

import json
from pathlib import Path

import streamlit as st

from agents.correlation_agent import correlate
from agents.intake_agent import extract_indicators
from agents.report_agent import build_timeline, generate_report


ROOT = Path(__file__).parent
SAMPLE_PATH = ROOT / "mock_data" / "sample_complaint.txt"


def _read_mock_data(filename):
    with (ROOT / "mock_data" / filename).open(encoding="utf-8") as data_file:
        return json.load(data_file)


def _clear_opposite_review(other_key):
    if st.session_state.get(other_key):
        st.session_state[other_key] = False
    st.session_state.final_report = None


def _complaint_text(raw_input):
    """Keep JSON input easy to search without discarding its original fields."""
    try:
        parsed = json.loads(raw_input)
    except (TypeError, json.JSONDecodeError):
        return raw_input
    if isinstance(parsed, str):
        return parsed
    return json.dumps(parsed, ensure_ascii=False, indent=2)


st.set_page_config(page_title="CyberTrace AI", page_icon="CT", layout="wide")
st.title("CyberTrace AI")
st.caption("Cybercrime investigation assistant | TN Police Hackathon 2026 | Track 1")

if "pipeline" not in st.session_state:
    st.session_state.pipeline = None
if "final_report" not in st.session_state:
    st.session_state.final_report = None

with st.sidebar:
    st.header("Case intake")
    uploaded_file = st.file_uploader("Upload complaint (.txt or .json)", type=["txt", "json"])
    if st.button("Load sample complaint", use_container_width=True):
        st.session_state.complaint_text = SAMPLE_PATH.read_text(encoding="utf-8")
    pasted_text = st.text_area(
        "Or paste complaint text / JSON",
        height=240,
        key="complaint_text",
        placeholder="Paste the complaint narrative or a JSON complaint record...",
    )
    run_investigation = st.button("Run investigation", type="primary", use_container_width=True)

if run_investigation:
    if uploaded_file is not None:
        raw_input = uploaded_file.getvalue().decode("utf-8-sig", errors="replace")
    else:
        raw_input = pasted_text

    if not raw_input.strip():
        st.sidebar.error("Upload or enter a complaint before running the agents.")
    else:
        complaint = _complaint_text(raw_input)
        cases = _read_mock_data("cases.json")
        transactions = _read_mock_data("transactions.json")

        with st.status("Running investigation agents...", expanded=True) as status:
            indicators = extract_indicators(complaint, evidence_text=raw_input)
            st.write("Intake agent: extracted indicators and classified the complaint.")
            correlations = correlate(indicators, cases, transactions)
            st.write("Correlation agent: searched the simulated case and transaction records.")
            timeline = build_timeline(complaint, indicators, correlations)
            st.write("Report agent: assembled a chronological draft timeline.")
            status.update(label="Agent pipeline complete", state="complete", expanded=False)

        st.session_state.pipeline = {
            "raw_input": raw_input,
            "complaint": complaint,
            "indicators": indicators,
            "correlations": correlations,
            "timeline": timeline,
        }
        st.session_state.final_report = None
        for key in list(st.session_state.keys()):
            if key.startswith("review_verified_") or key.startswith("review_flagged_"):
                del st.session_state[key]

pipeline = st.session_state.pipeline
if pipeline:
    st.divider()
    st.subheader("Agent results")
    intake_tab, correlation_tab, timeline_tab = st.tabs(
        ["1. Intake", "2. Correlation", "3. Timeline & summary"]
    )

    with intake_tab:
        st.markdown("**Complaint evidence hash (SHA-256)**")
        st.code(pipeline["indicators"]["complaint_sha256"], language=None)
        st.json(pipeline["indicators"])

    with correlation_tab:
        st.write(
            f"Matched {len(pipeline['correlations']['matched_cases'])} prior case(s) "
            f"and {len(pipeline['correlations']['matched_transactions'])} transaction(s)."
        )
        st.json(pipeline["correlations"])

    with timeline_tab:
        st.dataframe(pipeline["timeline"], use_container_width=True, hide_index=True)
        st.info("The final summary is generated after the investigator reviews each indicator.")

    st.divider()
    st.subheader("Investigator review")
    st.caption("Mark each extracted indicator as verified or flagged before generating the report.")
    review_states = {}
    all_indicators = [
        (category, value)
        for category, values in pipeline["indicators"]["indicators"].items()
        for value in values
    ]

    if not all_indicators:
        st.info("No indicators were extracted. The report can still be generated with the complaint hash.")

    for index, (category, value) in enumerate(all_indicators):
        verified_key = f"review_verified_{index}"
        flagged_key = f"review_flagged_{index}"
        verified_key_other = flagged_key
        flagged_key_other = verified_key
        if verified_key not in st.session_state:
            st.session_state[verified_key] = False
        if flagged_key not in st.session_state:
            st.session_state[flagged_key] = False

        label_column, verified_column, flagged_column = st.columns([5, 1, 1])
        label_column.write(f"**{category.replace('_', ' ').title()}**: `{value}`")
        verified = verified_column.checkbox(
            "Verified",
            key=verified_key,
            on_change=_clear_opposite_review,
            args=(verified_key_other,),
        )
        flagged = flagged_column.checkbox(
            "Flagged",
            key=flagged_key,
            on_change=_clear_opposite_review,
            args=(flagged_key_other,),
        )
        review_states[f"{category}:{value}"] = "verified" if verified else "flagged" if flagged else "pending"

    reviewed = all(state != "pending" for state in review_states.values())
    if st.button("Generate final report", type="primary", disabled=not reviewed):
        st.session_state.final_report = generate_report(
            complaint=pipeline["complaint"],
            indicators=pipeline["indicators"],
            correlations=pipeline["correlations"],
            timeline=pipeline["timeline"],
            review_statuses=review_states,
        )

    if st.session_state.final_report:
        report = st.session_state.final_report
        st.subheader("Approved investigation report")
        st.markdown(report["markdown"])
        markdown_column, json_column = st.columns(2)
        markdown_column.download_button(
            "Download Markdown report",
            data=report["markdown"],
            file_name="cybertrace_investigation_report.md",
            mime="text/markdown",
        )
        json_column.download_button(
            "Download JSON report",
            data=json.dumps(report["data"], indent=2, ensure_ascii=False),
            file_name="cybertrace_investigation_report.json",
            mime="application/json",
        )

st.caption("Demo data is fictional. This prototype supports investigation review; it does not make enforcement decisions.")