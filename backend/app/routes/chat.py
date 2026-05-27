from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import ChatLog
from ..schemas import ChatCard, ChatRequest
from ..services.answer_builder import build_card
from ..services.intent import detect_intent
from ..services.retriever import retrieve_chunks, retrieve_faq

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatCard)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    intent_name, needs_clarification, clarification_question = detect_intent(req.message)
    faq_hits = retrieve_faq(db, req.message, intent_name=intent_name, limit=2)
    chunk_hits = retrieve_chunks(db, req.message, intent_name=intent_name, limit=5)
    hits = sorted(faq_hits + chunk_hits, key=lambda x: x.score, reverse=True)[:5]
    card = build_card(db, req.message, intent_name, hits, needs_clarification, clarification_question)

    db.add(ChatLog(
        user_message=req.message,
        answer=card.text_summary,
        intent_name=card.intent_name,
        confidence=card.confidence,
        used_fallback=card.used_fallback,
    ))
    db.commit()
    return card
