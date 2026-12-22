"""Timeline and investigator-reviewed report generation."""

import hashlib
import json
from datetime import datetime, timezone


def _parse_timestamp(value):
    value = value.strip().replace(" at ", " ")
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        for pattern in (
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y",
            "%d-%m-%Y %H:%M",
            "%d-%m-%Y",
        ):
            try:
                return datetime.strptime(value, pattern)
            except ValueError:
                continue
    return None


def build_timeline(complaint, indicators, correlations):
    """Build a sorted timeline from extracted complaint times and matched transactions."""
    events = []
    for timestamp in indicators.get("indicators", {}).get("timestamps", []):
        parsed = _parse_timestamp(timestamp)
        if parsed:
            events.append({"timestamp": timestamp, "event": "Time mentioned in complaint", "source": "Complaint"})

    for transaction in correlations.get("matched_transactions", []):
        events.append(
            {
                "timestamp": transaction.get("timestamp", "Not specified"),
                "event": (
                    f"{transaction.get('channel', 'Transaction')} transfer of "
                    f"INR {transaction.get('amount_inr', 'unknown')}"
                ),
                "source": f"Simulated transaction {transaction.get('transaction_id', 'record')}",
            }
        )

    def sort_key(event):
        parsed = _parse_timestamp(event["timestamp"])
        if parsed is None:
            return (float("inf"), event["source"])
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        else:
            parsed = parsed.astimezone(timezone.utc)
        return (parsed.timestamp(), event["source"])

    events.sort(key=sort_key)
    return events


def generate_report(complaint, indicators, correlations, timeline, review_statuses):
    """Create Markdown and JSON report data with deterministic evidence hashes."""
    complaint_hash = indicators["complaint_sha256"]
    transaction_hashes = {
        transaction.get("transaction_id", f"transaction_{index + 1}"): hashlib.sha256(
            json.dumps(transaction, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        for index, transaction in enumerate(correlations["matched_transactions"])
    }
    data = {
        "title": "CyberTrace AI Investigation Summary",
        "fraud_category": indicators["fraud_category"],
        "complaint_sha256": complaint_hash,
        "indicator_review": review_statuses,
        "indicators": indicators["indicators"],
        "correlations": correlations,
        "timeline": timeline,
        "evidence_sha256": {"original_complaint": complaint_hash, **transaction_hashes},
        "disclaimer": "Prototype output based on simulated data; findings require investigator verification.",
    }

    review_lines = [f"- `{indicator}`: **{status}**" for indicator, status in review_statuses.items()]
    timeline_lines = [
        f"- {event['timestamp']} | {event['event']} | {event['source']}" for event in timeline
    ] or ["- No timestamped events were identified."]
    markdown = "\n".join(
        [
            f"# {data['title']}",
            "",
            f"**Fraud category:** {data['fraud_category']}",
            f"**Matched prior cases:** {len(correlations['matched_cases'])}",
            f"**Matched transactions:** {len(correlations['matched_transactions'])}",
            "",
            "## Investigator review",
            *(review_lines or ["- No indicators required review."]),
            "",
            "## Incident timeline",
            *timeline_lines,
            "",
            "## Evidence SHA-256",
            f"- Original complaint: `{complaint_hash}`",
            *[
                f"- Transaction {transaction_id}: `{digest}`"
                for transaction_id, digest in transaction_hashes.items()
            ],
            "",
            "## Summary",
            f"The complaint yielded {sum(map(len, indicators['indicators'].values()))} extracted indicator(s). "
            f"Correlation identified {len(correlations['matched_cases'])} prior case(s) and "
            f"{len(correlations['matched_transactions'])} transaction(s) in the simulated dataset.",
            "",
            f"> {data['disclaimer']}",
        ]
    )
    return {"data": data, "markdown": markdown}