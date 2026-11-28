from fastapi import APIRouter, HTTPException

from app.llm import explain as explain_module
from app.ml import service
from app.schemas.analyze import AnalyzeRequest
from app.schemas.explain import ExplainResponse

router = APIRouter(prefix="/api")


@router.post("/explain", response_model=ExplainResponse)
def explain(request: AnalyzeRequest):
    try:
        return explain_module.explain(request.model_dump())
    except service.ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message})
