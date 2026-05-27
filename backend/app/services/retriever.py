import math
import re
from dataclasses import dataclass
from sqlalchemy.orm import Session
from ..models import KnowledgeChunk, ManualFAQ

TOKEN_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9]{3,}")


@dataclass
class RetrievedChunk:
    id: int
    title: str
    text: str
    source_url: str
    tags: str
    score: float


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]


def lexical_score(query: str, text: str, tags: str = "") -> float:
    q = tokenize(query)
    if not q:
        return 0.0
    doc = tokenize(text + " " + tags)
    if not doc:
        return 0.0
    doc_counts = {t: doc.count(t) for t in set(doc)}
    score = 0.0
    for term in q:
        tf = doc_counts.get(term, 0)
        if tf:
            score += 1.0 + math.log(tf)
    # Bonus for phrase-ish overlap in original text.
    q_text = " ".join(q)
    t_low = text.lower()
    if len(q_text) > 8 and q_text in t_low:
        score += 3.0
    return score / (len(q) + 2.0)


def retrieve_chunks(db: Session, query: str, intent_name: str = "general", limit: int = 5) -> list[RetrievedChunk]:
    chunks = db.query(KnowledgeChunk).limit(5000).all()
    ranked: list[RetrievedChunk] = []
    for ch in chunks:
        score = lexical_score(query, ch.text, ch.tags)
        if intent_name != "general" and intent_name in (ch.tags or ""):
            score += 0.12
        if score > 0:
            ranked.append(RetrievedChunk(
                id=ch.id,
                title=ch.title or "Источник",
                text=ch.text,
                source_url=ch.source_url,
                tags=ch.tags or "",
                score=round(float(score), 4),
            ))
    ranked.sort(key=lambda x: x.score, reverse=True)
    return ranked[:limit]


def retrieve_faq(db: Session, query: str, intent_name: str = "general", limit: int = 3) -> list[RetrievedChunk]:
    faqs = db.query(ManualFAQ).filter(ManualFAQ.is_active.is_(True)).all()
    ranked: list[RetrievedChunk] = []
    for faq in faqs:
        score = lexical_score(query, faq.question + " " + faq.answer, faq.intent_name)
        if intent_name != "general" and faq.intent_name == intent_name:
            score += 0.2
        if score > 0:
            ranked.append(RetrievedChunk(
                id=faq.id,
                title="Ручной FAQ",
                text=faq.answer,
                source_url=faq.source_url or "manual_faq",
                tags=faq.intent_name,
                score=round(float(score), 4),
            ))
    ranked.sort(key=lambda x: x.score, reverse=True)
    return ranked[:limit]
