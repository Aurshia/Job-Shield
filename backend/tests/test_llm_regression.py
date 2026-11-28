"""Sentences produced by the real qwen2.5:3b-instruct on the developer's laptop (2026-11-28)."""
import pytest

from app.llm.validate import check_sentence

AD = "no experience needed earn $500 per day pay a registration fee of $50 via western union send your bank account hr.jobs@gmail.com"
SRC = "".join(AD.split())

SPECULATIVE = [
    "Urgency in title may indicate fraudulent intent.",
    "Low barrier claim suggests potential scam.",
    "High income promise may be misleading.",
    "Contact via messaging app may be for phishing.",
    "Contact email may be for credential theft.",
    "Multiple payment requests in the job description are unusual and suspicious.",
    "Ad contains payment requests via Western Union and a registration fee, raising suspicion.",
]
NEUTRAL = [
    "Specific payment method requested.",
    "Request for sensitive personal information.",
    "Registration fee request for entry into job.",
    "Immediate application request for urgency effect.",
    "Asks for a payment before any work starts.",
    "This does not mean the ad is fraudulent.",
]


@pytest.mark.parametrize("text", SPECULATIVE)
def test_speculative_sentences_from_real_qwen_are_rejected(text):
    ok, reason = check_sentence(text, 220, SRC)
    assert ok is False, reason


@pytest.mark.parametrize("text", NEUTRAL)
def test_neutral_descriptive_sentences_are_accepted(text):
    ok, reason = check_sentence(text, 220, SRC)
    assert ok is True, reason
