"""Grounded explanations: deterministic templates, optionally paraphrased by local Qwen.

The verdict and the evidence always come from the ML service and the fixed rules.
Qwen may only add short sentences for those signals, and every sentence is validated.
Anything rejected, or any Ollama failure, falls back to deterministic templates.
"""
import time

from app.ml import service
from app.llm import ollama_client
from app.llm.ollama_client import OllamaError
from app.llm.prompt import RESPONSE_SCHEMA, build_messages
from app.llm.validate import validate_llm_output
from app.core.config import settings
from app.ml.evidence import FIELDS

TEMPLATES = {
    "payment_request": 'The ad mentions "{t}", wording about a fee, deposit or money transfer. Requests for money up front are worth checking independently.',
    "sensitive_info_request": 'The ad refers to sharing sensitive personal or financial details ("{t}"). It is worth confirming the employer is genuine before sharing such details.',
    "income_claim": 'The ad makes an income claim ("{t}"). Strong pay claims are worth comparing with the role described.',
    "low_barrier_claim": 'The ad says no experience or skills are needed ("{t}"). This appears in some entry-level jobs and in some misleading ads.',
    "urgency": 'The ad uses urgent wording ("{t}"). Pressure to act quickly appears in some misleading ads and also in genuine hiring.',
    "contact_email": 'The ad gives an email address for contact ("{t}"). It is worth checking that it matches the employer\'s official domain.',
    "messaging_app": 'The ad mentions a chat or messaging app ("{t}") for contact. It is worth checking this against the employer\'s official channels.',
}


MAX_LLM_SIGNALS = 5
PRIORITY = ["payment_request", "sensitive_info_request", "income_claim", "contact_email", "messaging_app", "low_barrier_claim", "urgency"]


def _pick_for_llm(signals):
    ranked = sorted(signals, key=lambda s: (PRIORITY.index(s["category"]) if s["category"] in PRIORITY else 99))
    chosen = {s["id"] for s in ranked[:MAX_LLM_SIGNALS]}
    return [s for s in signals if s["id"] in chosen]  # keep original order


def _summary_template(status, k):
    if status == "flagged_for_review":
        if k:
            return (f"The screening model flagged this ad for review because its wording resembles fraudulent ads in its training data. "
                    f"{k} highlighted phrase(s) below may deserve a closer look. This is not a finding that the ad is fraudulent.")
        return ("The screening model flagged this ad for review, but no specific phrases matched the fixed rules, "
                "so the flag cannot be explained by highlighted phrases. This is not a finding that the ad is fraudulent.")
    if status == "not_flagged":
        if k:
            return (f"The screening model did not flag this ad. {k} highlighted phrase(s) below are shown for your attention. "
                    "This does not confirm that the ad is genuine.")
        return "The screening model did not flag this ad and no phrases matched the fixed rules. This does not confirm that the ad is genuine."
    return "There is not enough text to assess this ad, so no model assessment was made."


def _ad_text(record):
    return " ".join(str(record.get(f)) for f in FIELDS if isinstance(record.get(f), str))


def explain(record):
    started = time.perf_counter()
    analysis = service.analyze(record)  # may raise ModelUnavailable (handled by the API as 503)
    status = analysis["status"]

    signals = []
    for i, ev in enumerate(analysis["evidence"], start=1):
        signals.append({**ev, "id": f"E{i}"})
    observations = [
        {"id": f"O{i}", "code": o["code"], "explanation": o["note"], "source": "template"}
        for i, o in enumerate(analysis["observations"], start=1)
    ]

    template_text = {s["id"]: TEMPLATES[s["category"]].format(t=s["text"]) for s in signals}
    summary = _summary_template(status, len(signals))
    summary_source = "template"
    signal_source = {s["id"]: "template" for s in signals}
    llm_status = "skipped_insufficient_information" if status == "insufficient_information" else "skipped_no_evidence"
    llm_model = None
    final_text = dict(template_text)

    if status != "insufficient_information" and signals:
        llm_model = settings.ollama_model
        try:
            asked = _pick_for_llm(signals)
            parsed, _meta = ollama_client.chat_json(build_messages(analysis["label"], asked, record), RESPONSE_SCHEMA)
            checked = validate_llm_output(parsed, asked, _ad_text(record))
            if checked["summary"]:
                summary, summary_source = checked["summary"], "llm"
            for sid, text in checked["signals"].items():
                final_text[sid] = text
                signal_source[sid] = "llm"
            used = (summary_source == "llm") + len(checked["signals"])
            total = 1 + len(asked)
            llm_status = "ok" if used == total else ("partial" if used else "rejected_by_validation")
        except OllamaError as exc:
            llm_status = exc.code

    sources = {summary_source, *signal_source.values()}
    overall = "llm" if sources == {"llm"} else ("template" if sources == {"template"} else "mixed")

    return {
        "status": status,
        "label": analysis["label"],
        "message": analysis["message"],
        "explanation": {
            "summary": summary,
            "summary_source": summary_source,
            "signals": [
                {
                    "id": s["id"],
                    "category": s["category"],
                    "label": s["label"],
                    "field": s["field"],
                    "evidence_text": s["text"],
                    "start": s["start"],
                    "end": s["end"],
                    "explanation": final_text[s["id"]],
                    "source": signal_source[s["id"]],
                }
                for s in signals
            ],
            "observations": observations,
            "source": overall,
            "llm_status": llm_status,
            "llm_model": llm_model,
            "latency_ms": int((time.perf_counter() - started) * 1000),
        },
        "disclaimer": service.DISCLAIMER,
    }
