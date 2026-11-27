import math

import pandas as pd

from app.ml.preprocess import (
    EMAIL_TOKEN,
    PHONE_TOKEN,
    URL_TOKEN,
    build_text,
    clean_text,
)


def test_html_is_stripped_and_entities_decoded():
    out = clean_text("<p>Fast &amp; easy <b>work</b></p><ul><li>Pay</li></ul>")
    assert "<" not in out and ">" not in out
    assert out == "Fast & easy work Pay"


def test_script_and_style_content_removed():
    out = clean_text("Hello<script>alert('x')</script><style>p{color:red}</style> world")
    assert out == "Hello world"


def test_whitespace_and_nbsp_normalised():
    assert clean_text("a\xa0\xa0b \n\t c") == "a b c"


def test_negation_is_preserved():
    out = clean_text("No experience needed. Do not pay fees. Without interview.").lower()
    for word in ("no", "not", "without"):
        assert word in out.split() or f"{word}" in out


def test_masked_tokens_map_to_generic_tokens():
    out = clean_text("Mail #EMAIL_ab12cd# or visit #URL_ff00aa# or call #PHONE_99ee11#")
    assert EMAIL_TOKEN in out and URL_TOKEN in out and PHONE_TOKEN in out
    assert "#" not in out


def test_real_email_url_phone_map_to_same_tokens():
    out = clean_text("Send CV to hr@example.com, see https://example.com/job, call +92 300 1234567")
    assert EMAIL_TOKEN in out and URL_TOKEN in out and PHONE_TOKEN in out
    assert "@" not in out and "http" not in out


def test_empty_and_missing_input():
    assert clean_text("") == ""
    assert clean_text(None) == ""
    assert clean_text(float("nan")) == ""
    assert clean_text("   \n ") == ""
    assert build_text({}) == ""
    assert build_text("") == ""


def test_malformed_html_does_not_crash():
    assert "text" in clean_text("<div<<p>text</")


def test_build_text_uses_field_markers_in_fixed_order():
    out = build_text({"description": "desc", "title": "Title", "benefits": None})
    assert out == "[title] Title [description] desc"


def test_string_input_is_treated_as_description():
    assert build_text("Great job") == "[description] Great job"


def test_pandas_row_and_dict_give_identical_text():
    record = {"title": "Dev", "description": "<p>Build things</p>", "requirements": float("nan")}
    row = pd.Series(record)
    assert build_text(row) == build_text(record)


def test_training_and_inference_paths_are_identical():
    # one shared function is used by both paths, so the features must match
    record = {"title": "Dev", "company_profile": "ACME", "description": "No fees"}
    df = pd.DataFrame([record])
    train_side = df.apply(build_text, axis=1).iloc[0]
    infer_side = build_text(record)
    assert train_side == infer_side
