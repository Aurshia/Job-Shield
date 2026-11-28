"""Deterministic evidence extraction (no model involved).

Reports only:
- exact spans of the submitted text that match fixed patterns, with offsets, and
- clear non-text observations (missing field, counts).
It never decides whether an ad is fraudulent.
"""
import re

FIELDS = ["title", "company_profile", "description", "requirements", "benefits"]
MAX_PER_CATEGORY = 3
MAX_TOTAL = 12

LABELS = {
    "payment_request": "Mentions a fee, deposit or money transfer",
    "sensitive_info_request": "Asks for sensitive personal or financial details",
    "income_claim": "Makes an income claim",
    "low_barrier_claim": "Says no experience or skills are needed",
    "urgency": "Uses urgent wording",
    "contact_email": "Gives an email address for contact",
    "messaging_app": "Mentions a chat or messaging app",
}

_F = re.IGNORECASE
PATTERNS = [
    ("payment_request", re.compile(r"\b(?:registration|processing|training|application|admin(?:istration)?|starter kit|background check|security)\s+(?:fee|deposit|charge)s?\b", _F)),
    ("payment_request", re.compile(r"\b(?:pay|send|wire|transfer)\s+(?:a\s+|an\s+|the\s+|some\s+)?(?:small\s+)?(?:fee|deposit|money|payment|funds)\b", _F)),
    ("payment_request", re.compile(r"\bup-?front\s+(?:payment|fee|cost)s?\b", _F)),
    ("payment_request", re.compile(r"\b(?:western union|moneygram|gift cards?)\b", _F)),
    ("sensitive_info_request", re.compile(r"\b(?:send|provide|submit|share|give|enter)\b[^.\n!?]{0,40}?\b(?:bank account|routing number|social security(?: number)?|ssn|passport|credit card|debit card)\b", _F)),
    ("income_claim", re.compile(r"\b(?:earn|make)\s+(?:up\s?to\s+)?[$£€]\s?\d[\d,]*(?:\.\d+)?(?:\s*(?:/|per|a|each)\s*(?:hour|hr|day|week|month)|\s*(?:daily|weekly|monthly))", _F)),
    ("income_claim", re.compile(r"\bguaranteed\s+(?:income|pay|salary|earnings|money)\b", _F)),
    ("income_claim", re.compile(r"\bmake\s+money\s+(?:fast|online|from home|quickly)\b", _F)),
    ("low_barrier_claim", re.compile(r"\bno\s+(?:prior\s+)?(?:experience|skills?|qualifications?)\s+(?:is\s+|are\s+)?(?:needed|necessary|required)\b", _F)),
    ("urgency", re.compile(r"\burgent(?:ly)?\b", _F)),
    ("urgency", re.compile(r"\bimmediate(?:ly)?\s+(?:start|hire|hiring|opening)s?\b", _F)),
    ("urgency", re.compile(r"\b(?:apply\s+(?:now|today|immediately)|act\s+now)\b", _F)),
    ("urgency", re.compile(r"\blimited\s+(?:positions|spots|openings)\b", _F)),
    ("contact_email", re.compile(r"#EMAIL_[0-9A-Za-z]+#")),
    ("contact_email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("messaging_app", re.compile(r"\b(?:whatsapp|telegram|signal app|skype)\b", _F)),
]

_CAPS = re.compile(r"(?<![#\w])[A-Z]{4,}(?![\w#])")


def _as_text(value):
    return value if isinstance(value, str) else ""


def extract_evidence(record):
    """Return a deterministic list of exact-span evidence items."""
    found = []
    for field_idx, field in enumerate(FIELDS):
        text = _as_text(record.get(field))
        if not text:
            continue
        for cat_idx, (category, pattern) in enumerate(PATTERNS):
            for m in pattern.finditer(text):
                found.append((field_idx, m.start(), -(m.end() - m.start()), cat_idx, category, m.start(), m.end()))
    found.sort()

    kept, per_cat, last_end = [], {}, {}
    for field_idx, _s, _neg, _c, category, start, end in found:
        if start < last_end.get(field_idx, -1):
            continue  # overlaps a span we already kept in this field
        if per_cat.get(category, 0) >= MAX_PER_CATEGORY:
            continue
        field = FIELDS[field_idx]
        kept.append(
            {
                "category": category,
                "label": LABELS[category],
                "field": field,
                "text": _as_text(record.get(field))[start:end],
                "start": start,
                "end": end,
            }
        )
        per_cat[category] = per_cat.get(category, 0) + 1
        last_end[field_idx] = end
        if len(kept) >= MAX_TOTAL:
            break
    return kept


def extract_observations(record):
    """Clear, non-text observations: missing fields and simple counts."""
    obs = []
    if not _as_text(record.get("company_profile")).strip():
        obs.append({"code": "missing_company_profile", "note": "No company profile text was provided."})
    description = _as_text(record.get("description"))
    words = len(description.split())
    if description.strip() and words < 30:
        obs.append({"code": "short_description", "note": f"The description has only {words} words."})
    all_text = " ".join(_as_text(record.get(f)) for f in FIELDS)
    bangs = all_text.count("!")
    if bangs >= 3:
        obs.append({"code": "many_exclamation_marks", "note": f"The text contains {bangs} exclamation marks."})
    caps = len(_CAPS.findall(all_text))
    if caps >= 5:
        obs.append({"code": "many_all_caps_words", "note": f"The text contains {caps} words written fully in capital letters."})
    return obs
