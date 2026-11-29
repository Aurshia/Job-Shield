from fastapi import APIRouter

from app.ml.model_info import get_model_info

router = APIRouter(prefix="/api")


@router.get("/model-info")
def model_info():
    return get_model_info()
