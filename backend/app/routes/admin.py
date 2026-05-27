from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import ActionLink, ChatLog, KnowledgeChunk, ManagedFile, SourcePage
from ..schemas import ActionLinkCreate, ManagedFileCreate

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    since = datetime.utcnow() - timedelta(days=30)
    total_dialogs = db.query(ChatLog).filter(ChatLog.created_at >= since).count()
    fallback_count = db.query(ChatLog).filter(ChatLog.created_at >= since, ChatLog.used_fallback.is_(True)).count()
    fallback_rate = round(fallback_count / total_dialogs, 4) if total_dialogs else 0.0

    top_questions = (
        db.query(ChatLog.user_message, func.count(ChatLog.id).label("cnt"))
        .filter(ChatLog.created_at >= since)
        .group_by(ChatLog.user_message)
        .order_by(func.count(ChatLog.id).desc())
        .limit(20)
        .all()
    )
    top_intents = (
        db.query(ChatLog.intent_name, func.count(ChatLog.id).label("cnt"))
        .filter(ChatLog.created_at >= since)
        .group_by(ChatLog.intent_name)
        .order_by(func.count(ChatLog.id).desc())
        .limit(20)
        .all()
    )
    blind_spots = (
        db.query(ChatLog.user_message, ChatLog.created_at)
        .filter(ChatLog.used_fallback.is_(True))
        .order_by(ChatLog.created_at.desc())
        .limit(50)
        .all()
    )

    return {
        "dialogs_30d": total_dialogs,
        "fallback_count_30d": fallback_count,
        "fallback_rate_30d": fallback_rate,
        "chunks_total": db.query(KnowledgeChunk).count(),
        "sources_total": db.query(SourcePage).count(),
        "files_total": db.query(ManagedFile).filter(ManagedFile.is_active.is_(True)).count(),
        "top_questions": [{"question": q, "count": c} for q, c in top_questions],
        "top_intents": [{"intent": i, "count": c} for i, c in top_intents],
        "blind_spots": [{"question": q, "created_at": dt.isoformat()} for q, dt in blind_spots],
    }


@router.post("/files")
def create_file(req: ManagedFileCreate, db: Session = Depends(get_db)):
    item = ManagedFile(**req.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "status": "created"}


@router.get("/files")
def list_files(db: Session = Depends(get_db)):
    rows = db.query(ManagedFile).order_by(ManagedFile.created_at.desc()).all()
    return [{"id": r.id, "intent_name": r.intent_name, "title": r.title, "file_url": r.file_url, "mime_type": r.mime_type, "is_active": r.is_active} for r in rows]


@router.post("/actions")
def create_action(req: ActionLinkCreate, db: Session = Depends(get_db)):
    item = ActionLink(**req.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "status": "created"}
