from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

from .analyze import AnalyzeRequest, AnalyzeResponse, Status
from .explain import Explanation


class SaveAnalysisRequest(AnalyzeRequest):
    """The ad fields plus explicit consent. The result is recomputed by the server, never taken from the client."""

    consent: StrictBool
    explanation: Explanation | None = None

    @model_validator(mode="after")
    def _need_consent(self):
        if self.consent is not True:
            raise ValueError("Saving needs explicit consent (consent: true).")
        return self


class SavedRef(BaseModel):
    id: int
    created_at: str


class HistoryItem(BaseModel):
    id: int
    created_at: str
    title: str
    status: Status


class HistoryList(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoryItem]


class SavedFields(BaseModel):
    title: str | None
    company_profile: str | None
    description: str | None
    requirements: str | None
    benefits: str | None


class HistoryRecord(BaseModel):
    id: int
    created_at: str
    fields: SavedFields
    analysis: AnalyzeResponse
    explanation: Explanation | None


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opinion: Literal["looks_legitimate", "looks_fraudulent", "unsure"]
    analysis_id: int | None = Field(default=None, ge=1)
    shown_status: Status | None = None
    note: str | None = Field(default=None, max_length=500)


class FeedbackSaved(BaseModel):
    id: int
