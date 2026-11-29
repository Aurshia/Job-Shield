import sqlite3

from fastapi import APIRouter, HTTPException, Query, Response

from app.db import database
from app.ml import service
from app.schemas.history import (
    FeedbackRequest,
    FeedbackSaved,
    HistoryList,
    HistoryRecord,
    SaveAnalysisRequest,
    SavedRef,
)

router = APIRouter(prefix="/api")


def _db_error(exc):
    # never include ad text in errors or logs
    return HTTPException(status_code=503, detail={"code": "database_error", "message": "The local database could not be used."})


@router.post("/history", response_model=SavedRef, status_code=201)
def save(request: SaveAnalysisRequest):
    fields = request.model_dump(exclude={"consent", "explanation"})
    try:
        analysis = service.analyze(fields)
    except service.ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail={"code": exc.code, "message": exc.message})
    explanation = request.explanation.model_dump() if request.explanation else None
    try:
        with database.connection() as conn:
            new_id, created = database.save_analysis(conn, fields, analysis, explanation)
    except sqlite3.Error as exc:
        raise _db_error(exc)
    return {"id": new_id, "created_at": created}


@router.get("/history", response_model=HistoryList)
def list_history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    try:
        with database.connection() as conn:
            total, items = database.list_analyses(conn, limit, offset)
    except sqlite3.Error as exc:
        raise _db_error(exc)
    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.get("/history/{analysis_id}", response_model=HistoryRecord)
def get_history(analysis_id: int):
    try:
        with database.connection() as conn:
            record = database.get_analysis(conn, analysis_id)
    except sqlite3.Error as exc:
        raise _db_error(exc)
    if record is None:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No saved analysis with that id."})
    return record


@router.delete("/history/{analysis_id}", status_code=204)
def delete_history(analysis_id: int):
    try:
        with database.connection() as conn:
            removed = database.delete_analysis(conn, analysis_id)
    except sqlite3.Error as exc:
        raise _db_error(exc)
    if not removed:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No saved analysis with that id."})
    return Response(status_code=204)


@router.post("/feedback", response_model=FeedbackSaved, status_code=201)
def feedback(request: FeedbackRequest):
    """Unverified opinion. Stored separately, contains no ad text, never used for retraining."""
    try:
        with database.connection() as conn:
            shown = request.shown_status
            if request.analysis_id is not None:
                shown = database.analysis_status(conn, request.analysis_id)
                if shown is None:
                    raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No saved analysis with that id."})
            new_id = database.add_feedback(conn, request.analysis_id, shown, request.opinion, request.note)
    except sqlite3.Error as exc:
        raise _db_error(exc)
    return {"id": new_id}
