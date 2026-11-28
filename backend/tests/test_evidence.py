from app.ml.evidence import FIELDS, extract_evidence, extract_observations

SCAM = {
    "title": "Data Entry URGENT!!!",
    "description": (
        "No experience needed. Earn $500 per day from home. Pay a registration fee of $50 via Western Union. "
        "Send your bank account number. Contact us on WhatsApp or hr.jobs@gmail.com. Limited positions, apply now!"
    ),
}
LEGIT = {
    "title": "Software Engineer",
    "company_profile": "A hospital software company with 200 staff.",
    "description": "Build internal tools for clinicians, write tests and review code with a small team.",
}


def categories(items):
    return {i["category"] for i in items}


def test_every_evidence_span_is_an_exact_slice_of_the_source():
    items = extract_evidence(SCAM)
    assert items
    for it in items:
        assert SCAM[it["field"]][it["start"] : it["end"]] == it["text"]


def test_known_phrases_are_found():
    cats = categories(extract_evidence(SCAM))
    assert {"payment_request", "sensitive_info_request", "income_claim", "low_barrier_claim",
            "urgency", "contact_email", "messaging_app"} <= cats


def test_legitimate_text_has_no_payment_or_sensitive_evidence():
    cats = categories(extract_evidence(LEGIT))
    assert "payment_request" not in cats and "sensitive_info_request" not in cats


def test_masked_email_token_is_reported_as_exact_span():
    record = {"description": "Send your CV to #EMAIL_ab12cd34# today"}
    items = extract_evidence(record)
    assert any(i["category"] == "contact_email" and i["text"] == "#EMAIL_ab12cd34#" for i in items)


def test_output_is_deterministic_and_spans_do_not_overlap():
    a, b = extract_evidence(SCAM), extract_evidence(SCAM)
    assert a == b
    for field in FIELDS:
        spans = sorted((i["start"], i["end"]) for i in a if i["field"] == field)
        for (s1, e1), (s2, _e2) in zip(spans, spans[1:]):
            assert e1 <= s2


def test_caps_on_evidence_size():
    record = {"description": " ".join(["urgent"] * 50)}
    items = extract_evidence(record)
    assert len([i for i in items if i["category"] == "urgency"]) <= 3
    assert len(items) <= 12


def test_missing_none_and_non_string_fields_do_not_crash():
    assert extract_evidence({}) == []
    assert extract_evidence({"title": None, "description": 123}) == []
    assert isinstance(extract_observations({"title": None}), list)


def test_observations_are_clear_and_factual():
    codes = {o["code"] for o in extract_observations(SCAM)}
    assert "missing_company_profile" in codes
    assert "many_exclamation_marks" in codes
    legit_codes = {o["code"] for o in extract_observations(LEGIT)}
    assert "missing_company_profile" not in legit_codes
    caps = extract_observations({"company_profile": "x", "description": "WORK FROM HOME TODAY EARN MONEY NOW FAST " * 2})
    assert any(o["code"] == "many_all_caps_words" for o in caps)


def test_masked_tokens_do_not_count_as_shouting():
    record = {"company_profile": "x", "description": "Mail #EMAIL_AB12CD34# or #URL_FFEE0011# or #PHONE_ABCDEF12#"}
    assert not any(o["code"] == "many_all_caps_words" for o in extract_observations(record))
