from sqlalchemy.orm import Session
from ..config import get_settings
from ..models import ActionLink, ManagedFile
from ..schemas import ActionButton, AttachedFile, ChatCard, SourceLink
from .retriever import RetrievedChunk

settings = get_settings()


def compact_text(text: str, max_chars: int = 900) -> str:
    text = " ".join(text.split())
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return cut + "…"


def build_extractive_answer(message: str, chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return settings.chat_fallback_manager_text

    top = chunks[0]
    # MVP-safe answer: extractive, no unsupported facts.
    prefix = "Нашёл релевантную информацию в базе знаний. "
    if top.tags:
        prefix += f"Раздел: {top.tags}. "
    return prefix + compact_text(top.text, 850)


def build_card(db: Session, message: str, intent_name: str, chunks: list[RetrievedChunk], needs_clarification: bool, clarification_question: str | None) -> ChatCard:
    confidence = max([c.score for c in chunks], default=0.0)
    used_fallback = confidence < settings.min_confidence and not needs_clarification

    if needs_clarification:
        text = clarification_question or "Уточните, пожалуйста, какой раздел вас интересует."
        confidence = max(confidence, 0.05)
    elif used_fallback:
        text = settings.chat_fallback_manager_text
    else:
        text = build_extractive_answer(message, chunks)

    seen_urls = set()
    source_links: list[SourceLink] = []
    for c in chunks[:3]:
        if c.source_url and c.source_url not in seen_urls and c.source_url != "manual_faq":
            seen_urls.add(c.source_url)
            source_links.append(SourceLink(title=c.title or "Подробнее на сайте", url=c.source_url, score=c.score))

    files = db.query(ManagedFile).filter(
        ManagedFile.intent_name == intent_name,
        ManagedFile.is_active.is_(True),
    ).all()
    attached_files = [AttachedFile(id=f.id, title=f.title, url=f.file_url, mime_type=f.mime_type) for f in files]

    actions = db.query(ActionLink).filter(
        ActionLink.intent_name == intent_name,
        ActionLink.is_active.is_(True),
    ).all()
    action_buttons = [ActionButton(title=a.title, url=a.url) for a in actions]

    if used_fallback:
        action_buttons.append(ActionButton(title="Уточнить вопрос", url="#clarify"))
        action_buttons.append(ActionButton(title="Передать менеджеру", url="#manager"))

    return ChatCard(
        text_summary=text,
        source_links=source_links,
        attached_files=attached_files,
        call_to_action=action_buttons,
        confidence=round(float(confidence), 4),
        intent_name=intent_name,
        needs_clarification=needs_clarification,
        clarification_question=clarification_question,
        used_fallback=used_fallback,
    )
