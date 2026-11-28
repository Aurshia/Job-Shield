from fastapi import APIRouter, HTTPException

from app.ml import service
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse

router = APIRouter(prefix="/api")


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(request: AnalyzeRequest):
    try:
        return service.analyze(request.model_dump())
    except service.ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message})
