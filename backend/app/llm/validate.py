"""Checks that generated text only makes claims the source supports."""
import re

MAX_SUMMARY = 300
MAX_WHY = 220

_NEGATION = re.compile(r"\b(?:not|n't|never|cannot|no|neither|nor)\b", re.IGNORECASE)

# banned only when not negated nearby ("does not mean the ad is fraudulent" is fine)
_VERDICTS = [
    re.compile(r"\b(?:is|are|was|were|looks?|seems?|appears?)\s+(?:a\s+|an\s+|definitely\s+|clearly\s+|likely\s+)?(?:scam\w*|fraud\w*|fake|illegal|legit\w*|genuine|safe|trustworthy|real|authentic|bogus|phishing)\b", re.IGNORECASE),
    re.compile(r"\b(?:definitely|certainly|guarantee[sd]?|prov(?:es?|en)|confirm(?:s|ed)?|verified)\b", re.IGNORECASE),
    re.compile(r"\b(?:you should|do not apply|don't apply|avoid this|apply now|stay away)\b", re.IGNORECASE),
]
# accusation or speculation about intent: banned unless negated nearby
_ACCUSATIONS = re.compile(
    r"\b(?:fraud\w*|scam\w*|phish\w*|theft|thief|thieves|steal\w*|stole\w*|illegal|illicit|crimin\w*|suspicio\w*|suspect\w*|"
    r"decepti\w*|deceit\w*|deceiv\w*|mislead\w*|fake|bogus|sham|trick\w*|malicious|unsafe|risky|dangerous|"
    r"unusual|abnormal|strange|shady|dodgy|intent\w*|too good to be true)\b",
    re.IGNORECASE,
)
# banned always
_ALWAYS = [
    re.compile(r"%"),
    re.compile(r"\b(?:ignore|disregard)\b", re.IGNORECASE),
    re.compile(r"previous instructions|system prompt|as an ai|language model", re.IGNORECASE),
]
_FACT_TOKENS = re.compile(
    r"[$£€]\s?\d[\d,]*(?:\.\d+)?|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|https?://\S+|www\.\S+|\b\d[\d,]*(?:\.\d+)?\b"
)
_QUOTED = re.compile(r"[\"“]([^\"”]{3,})[\"”]")


def _norm(text):
    return re.sub(r"[\s,]+", "", str(text).lower())


def _negated(text, start):
    return bool(_NEGATION.search(text[max(0, start - 30) : start]))


def check_sentence(text, max_len, source_norm):
    """Return (ok, reason)."""
    if not isinstance(text, str) or not text.strip():
        return False, "empty"
    if len(text) > max_len:
        return False, "too_long"
    for pat in _ALWAYS:
        if pat.search(text):
            return False, "forbidden_wording"
    for m in _ACCUSATIONS.finditer(text):
        if not _negated(text, m.start()):
            return False, "accusation_or_speculation"
    for pat in _VERDICTS:
        for m in pat.finditer(text):
            if not _negated(text, m.start()):
                return False, "verdict_or_unsupported_claim"
    for m in _FACT_TOKENS.finditer(text):
        if _norm(m.group(0)) not in source_norm:
            return False, "number_or_contact_not_in_source"
    for m in _QUOTED.finditer(text):
        if _norm(m.group(1)) not in source_norm:
            return False, "quote_not_in_source"
    return True, ""


def validate_llm_output(parsed, signals, ad_text):
    """Keep only generated sentences that are supported by the ad and the verified signals."""
    result = {"summary": None, "signals": {}, "rejected": []}
    source_norm = _norm(ad_text) + "".join(_norm(s["text"]) for s in signals)

    items = parsed.get("signals")
    valid_ids = {s["id"] for s in signals}
    if not isinstance(items, list):
        result["rejected"].append("signals_not_a_list")
        return result
    for item in items:
        if not isinstance(item, dict) or item.get("id") not in valid_ids:
            result["rejected"].append("unknown_signal_id")
            return result  # a reference to something unsupported rejects the whole output

    ok, reason = check_sentence(parsed.get("summary"), MAX_SUMMARY, source_norm)
    if ok:
        result["summary"] = parsed["summary"].strip()
    else:
        result["rejected"].append(f"summary:{reason}")

    seen = set()
    for item in items:
        sid = item["id"]
        if sid in seen:
            result["rejected"].append(f"{sid}:duplicate")
            continue
        seen.add(sid)
        ok, reason = check_sentence(item.get("why"), MAX_WHY, source_norm)
        if ok:
            result["signals"][sid] = item["why"].strip()
        else:
            result["rejected"].append(f"{sid}:{reason}")
    return result
