"""Shared text preparation for training AND inference.

The same functions must be used in both places so the model sees identical
features. Design choices:
- HTML is stripped with the standard-library parser (scripts/styles dropped).
- Whitespace (including non-breaking spaces) is normalised.
- Emails, URLs and phone numbers become generic tokens. The EMSCAD data already
  masks them as #EMAIL_xxx#, #URL_xxx#, #PHONE_xxx#; real pasted ads contain real
  ones, so both forms map to the same tokens.
- No stop-word removal, so negations like "no", "not", "without" are kept.
- Lower-casing is left to the TF-IDF vectorizer.
"""
import html
import math
import re
from html.parser import HTMLParser

FIELDS = ["title", "company_profile", "description", "requirements", "benefits"]

EMAIL_TOKEN = "emailtoken"
URL_TOKEN = "urltoken"
PHONE_TOKEN = "phonetoken"

_MASKED_EMAIL = re.compile(r"#EMAIL_[0-9A-Za-z]+#")
_MASKED_URL = re.compile(r"#URL_[0-9A-Za-z]+#")
_MASKED_PHONE = re.compile(r"#PHONE_[0-9A-Za-z]+#")
_REAL_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_REAL_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
_REAL_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")
_WS = re.compile(r"\s+")

_BLOCK_TAGS = {"br", "p", "div", "li", "ul", "ol", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in _BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag in _BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def strip_html(text):
    parser = _TextExtractor()
    try:
        parser.feed(text)
        parser.close()
    except Exception:  # malformed markup: fall back to a crude tag removal
        return re.sub(r"<[^>]*>", " ", text)
    return "".join(parser.parts)


def _is_missing(value):
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return False


def clean_text(value):
    """Clean one text field. Missing or non-text input gives an empty string."""
    if _is_missing(value):
        return ""
    text = str(value)
    text = strip_html(text)
    text = html.unescape(text).replace("\xa0", " ")
    text = _MASKED_EMAIL.sub(f" {EMAIL_TOKEN} ", text)
    text = _MASKED_URL.sub(f" {URL_TOKEN} ", text)
    text = _MASKED_PHONE.sub(f" {PHONE_TOKEN} ", text)
    text = _REAL_EMAIL.sub(f" {EMAIL_TOKEN} ", text)
    text = _REAL_URL.sub(f" {URL_TOKEN} ", text)
    text = _REAL_PHONE.sub(f" {PHONE_TOKEN} ", text)
    return _WS.sub(" ", text).strip()


def build_text(record):
    """Combine the fields of one ad into the single string the model reads.

    `record` is a dict (or pandas row) with any of FIELDS, or a plain string
    which is treated as the description. Field names are added as markers so
    the model can tell title text from description text.
    """
    if isinstance(record, str):
        record = {"description": record}
    parts = []
    for field in FIELDS:
        cleaned = clean_text(record.get(field) if hasattr(record, "get") else None)
        if cleaned:
            parts.append(f"[{field}] {cleaned}")
    return " ".join(parts)
