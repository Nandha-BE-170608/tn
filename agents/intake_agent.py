"""Rule-based complaint intake with an optional, dependency-free LLM hook."""

import hashlib
import ipaddress
import re


PATTERNS = {
    "phone_numbers": re.compile(r"(?<!\w)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\w)"),
    "upi_ids": re.compile(r"(?<![\w.+-])[a-z0-9._-]{2,256}@[a-z][a-z0-9.-]{1,63}\b", re.I),
    "urls": re.compile(r"\bhttps?://[^\s<>\"']+", re.I),
    "ip_addresses": re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?!\d|\.\d)"),
    "timestamps": re.compile(
        r"\b(?:\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?Z?"
        r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}(?:\s+(?:at\s+)?\d{1,2}:\d{2}(?::\d{2})?)?)\b",
        re.I,
    ),
    "bank_accounts": re.compile(
        r"\b(?:account(?:\s*(?:no\.?|number))?|a/c|acct\.?)[\s:#-]*(\d{9,18})\b", re.I
    ),
}

EMAIL_HOSTS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com"}


def _unique(values):
    return list(dict.fromkeys(value.rstrip(".,);]") for value in values))


def _fraud_category(text):
    lowered = text.lower()
    categories = [
        ("UPI/payment fraud", ("upi", "qr code", "collect request", "payment")),
        ("Phishing", ("phishing", "fake link", "website", "url", "link")),
        ("Impersonation", ("impersonat", "police officer", "bank officer", "customer care")),
        ("Investment fraud", ("investment", "trading", "crypto", "returns")),
    ]
    matches = [name for name, terms in categories if any(term in lowered for term in terms)]
    return ", ".join(matches) if matches else "Unclassified cybercrime complaint"


def extract_indicators(text, llm_extractor=None, evidence_text=None):
    """Extract common clues locally; merge optional LLM results when supplied.

    ``llm_extractor`` is a callable accepting complaint text and returning a
    mapping with the same indicator keys. No network or model dependency is
    imported by this module.
    """
    text = text or ""
    extracted = {key: _unique(pattern.findall(text)) for key, pattern in PATTERNS.items()}

    extracted["bank_accounts"] = _unique(PATTERNS["bank_accounts"].findall(text))
    extracted["upi_ids"] = [
        value for value in extracted["upi_ids"] if value.rsplit("@", 1)[-1].lower() not in EMAIL_HOSTS
    ]
    extracted["urls"] = [value.rstrip(".,);]") for value in extracted["urls"]]
    extracted["ip_addresses"] = [
        value for value in extracted["ip_addresses"] if _is_valid_ip(value)
    ]

    if llm_extractor is not None:
        try:
            optional_results = llm_extractor(text) or {}
            for key in extracted:
                extracted[key] = _unique(extracted[key] + list(optional_results.get(key, [])))
        except Exception:
            pass

    return {
        "indicators": extracted,
        "fraud_category": _fraud_category(text),
        "complaint_sha256": hashlib.sha256((evidence_text if evidence_text is not None else text).encode("utf-8")).hexdigest(),
    }


def _is_valid_ip(value):
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False