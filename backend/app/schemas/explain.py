from typing import Literal

from pydantic import BaseModel

from .analyze import Status


class SignalExplanation(BaseModel):
    id: str
    category: str
    label: str
    field: str
    evidence_text: str
    start: int
    end: int
    explanation: str
    source: Literal["llm", "template"]


class ObservationExplanation(BaseModel):
    id: str
    code: str
    explanation: str
    source: Literal["template"]


class Explanation(BaseModel):
    summary: str
    summary_source: Literal["llm", "template"]
    signals: list[SignalExplanation]
    observations: list[ObservationExplanation]
    source: Literal["llm", "mixed", "template"]
    llm_status: str
    llm_model: str | None
    latency_ms: int


class ExplainResponse(BaseModel):
    status: Status
    label: str
    message: str
    explanation: Explanation
    disclaimer: str
