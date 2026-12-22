# CyberTrace AI

CyberTrace AI is a lightweight, offline-first hackathon prototype for reviewing cybercrime complaints. It demonstrates a multi-step agent workflow: extract clues, compare them with simulated records, review the results, and export a report. All people, identifiers, and records in `mock_data/` are fictional.

## Requirements

- Python 3.9 or newer
- pip

## Run locally

```bash
python -m venv .venv
```

Activate the environment, then install and launch:

```bash
pip install -r requirements.txt
streamlit run app.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. The app opens at the local URL printed by Streamlit, usually `http://localhost:8501`.

## Demo flow

1. Select **Load sample complaint**, or upload/paste a plain-text or JSON complaint.
2. Select **Run investigation** to see extracted clues, simulated matches, and a timeline.
3. Mark every extracted indicator as **Verified** or **Flagged**. The final report button stays disabled while an indicator is pending review.
4. Generate and download the report as Markdown or JSON.

The complaint SHA-256 is calculated from the original text supplied to the pipeline. Matched transaction records also receive hashes in the final report. The optional `llm_extractor` callable in `agents/intake_agent.py` can be connected to a locally available model or a service by a developer; no LLM package, credentials, or network access are required for the default workflow.

## Project layout

```text
app.py
agents/
  intake_agent.py
  correlation_agent.py
  report_agent.py
mock_data/
  sample_complaint.txt
  cases.json
  transactions.json
requirements.txt
```

This is a teaching/demo prototype, not a production investigation system. Correlation is exact-match only, mock data is not authoritative, and every lead requires independent investigator verification.