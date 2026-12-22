"""Exact-match correlation against the prototype's simulated records."""

import re


def _normalize(value):
    value = str(value).strip().lower()
    if re.fullmatch(r"[\d+\s()-]+", value):
        return re.sub(r"\D", "", value)
    return value


def _indicator_values(indicators):
    return {
        category: {_normalize(value) for value in values}
        for category, values in indicators.get("indicators", {}).items()
    }


def _matched_categories(record, extracted):
    matched = []
    record_indicators = record.get("indicators", {})
    for category, values in extracted.items():
        known_values = {_normalize(value) for value in record_indicators.get(category, [])}
        if known_values.intersection(values):
            matched.append(category)
    return matched


def correlate(indicators, cases, transactions):
    """Return prior cases and transactions sharing one or more exact clues."""
    extracted = _indicator_values(indicators)
    matched_cases = []
    matched_transactions = []
    linked_accounts = set()

    for case in cases:
        categories = _matched_categories(case, extracted)
        if categories:
            matched_cases.append({**case, "matched_categories": categories})

    for transaction in transactions:
        categories = _matched_categories(transaction, extracted)
        if categories:
            matched_transactions.append({**transaction, "matched_categories": categories})
            for key in ("from_account", "to_account", "from_upi", "to_upi"):
                if transaction.get(key):
                    linked_accounts.add(transaction[key])

    return {
        "matched_cases": matched_cases,
        "matched_transactions": matched_transactions,
        "linked_accounts": sorted(linked_accounts),
        "match_method": "Exact normalized indicator match; records are simulated.",
    }