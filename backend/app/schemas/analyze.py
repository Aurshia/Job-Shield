"""Request and response schemas for POST /api/analyze."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_TOTAL_CHARS = 40_000

Status = Literal["flagged_for_review", "not_flagged", "insufficient_information"]


class AnalyzeRequest(BaseModel):
    """Ad fields. All are optional, but at least one must contain text.

    Text is kept exactly as submitted, so evidence offsets refer to it.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=300)
    company_profile: str | None = Field(default=None, max_length=5_000)
    description: str | None = Field(default=None, max_length=20_000)
    requirements: str | None = Field(default=None, max_length=10_000)
    benefits: str | None = Field(default=None, max_length=5_000)

    @model_validator(mode="after")
    def _check_content(self):
        values = [v for v in (self.title, self.company_profile, self.description, self.requirements, self.benefits) if v]
        if not any(v.strip() for v in values):
            raise ValueError("Provide text in at least one field (title, company_profile, description, requirements or benefits).")
        if sum(len(v) for v in values) > MAX_TOTAL_CHARS:
            raise ValueError(f"Total text is too long (limit {MAX_TOTAL_CHARS} characters).")
        return self


class EvidenceItem(BaseModel):
    category: str
    label: str
    field: str
    text: str  # exact span copied from the submitted field
    start: int
    end: int


class Observation(BaseModel):
    code: str
    note: str


class ModelInfo(BaseModel):
    name: str
    version: str
    trained_on: str
    limitations: str


class AnalyzeResponse(BaseModel):
    status: Status
    label: str
    message: str
    evidence: list[EvidenceItem]
    evidence_note: str
    observations: list[Observation]
    model: ModelInfo | None
    disclaimer: str
