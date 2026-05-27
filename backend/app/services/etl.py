import json
import re
from pathlib import Path
from urllib.parse import urljoin
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from ..models import ActionLink, KnowledgeChunk, ManagedFile, ManualFAQ, SourcePage

BLOCK_TAGS = ["script", "style", "noscript", "svg", "form"]
NOISE_PATTERNS = [
    r"Политика\s+конфиденциальности.*",
    r"©\s*\d{4}.*",
]


def normalize_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    for pattern in NOISE_PATTERNS:
        text = re.sub(pattern, "", text, flags=re.I)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> list[str]:
    text = normalize_text(text)
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunk = text[start:end]
        if end < len(text):
            chunk = chunk.rsplit(" ", 1)[0]
        chunk = chunk.strip()
        if len(chunk) > 80:
            chunks.append(chunk)
        start = max(end - overlap, end) if end == len(text) else max(0, end - overlap)
        if end == len(text):
            break
    return chunks


def extract_html(html: str, url: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.select(",".join(BLOCK_TAGS)):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    main = soup.find("main") or soup.body or soup
    text = main.get_text(" ", strip=True)
    return title, normalize_text(text)


def fetch_url(url: str, timeout: float = 20.0) -> tuple[str, str]:
    headers = {"User-Agent": "ElionRAGMVP/0.1 (+educational MVP crawler)"}
    with httpx.Client(follow_redirects=True, timeout=timeout, headers=headers) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return extract_html(resp.text, str(resp.url))


def ingest_url(db: Session, url: str, source_group: str = "web", max_chunks: int = 30) -> dict:
    title, text = fetch_url(url)
    page = db.query(SourcePage).filter(SourcePage.url == url).one_or_none()
    if not page:
        page = SourcePage(url=url, title=title, source_group=source_group)
        db.add(page)
        db.flush()
    else:
        page.title = title
        page.source_group = source_group
        db.query(KnowledgeChunk).filter(KnowledgeChunk.source_page_id == page.id).delete()

    chunks = chunk_text(text)[:max_chunks]
    for idx, chunk in enumerate(chunks):
        db.add(KnowledgeChunk(
            source_page_id=page.id,
            source_url=url,
            title=f"{title} / chunk {idx + 1}",
            text=chunk,
            tags=source_group,
        ))
    db.commit()
    return {"url": url, "title": title, "chunks": len(chunks)}


def read_sitemap_urls(sitemap_url: str, limit: int = 20) -> list[str]:
    headers = {"User-Agent": "ElionRAGMVP/0.1 (+educational MVP crawler)"}
    with httpx.Client(follow_redirects=True, timeout=20.0, headers=headers) as client:
        resp = client.get(sitemap_url)
        resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "xml")
    urls = [loc.get_text(strip=True) for loc in soup.find_all("loc")]
    # Tilda may expose nested sitemaps; this MVP keeps only page URLs.
    urls = [u for u in urls if not u.endswith(".xml")]
    return urls[:limit]


def ingest_seed(db: Session, seed_path: str) -> dict:
    path = Path(seed_path)
    if not path.exists():
        # Docker fallback: data is mounted into /data.
        alt = Path("/data/seed_documents.json")
        if alt.exists():
            path = alt
        else:
            raise FileNotFoundError(f"Seed file not found: {seed_path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    added_chunks = 0

    for doc in data.get("documents", []):
        url = doc.get("source_url", "manual_seed")
        title = doc.get("title", url)
        tags = ",".join(doc.get("tags", []))
        page = db.query(SourcePage).filter(SourcePage.url == url).one_or_none()
        if not page:
            page = SourcePage(url=url, title=title, source_group="seed")
            db.add(page)
            db.flush()
        for text in chunk_text(doc.get("text", ""), chunk_size=900, overlap=100):
            exists = db.query(KnowledgeChunk).filter(KnowledgeChunk.source_url == url, KnowledgeChunk.text == text).one_or_none()
            if exists:
                continue
            db.add(KnowledgeChunk(source_page_id=page.id, source_url=url, title=title, text=text, tags=tags))
            added_chunks += 1

    for faq in data.get("manual_faq", []):
        exists = db.query(ManualFAQ).filter(ManualFAQ.question == faq["question"]).one_or_none()
        if not exists:
            db.add(ManualFAQ(**faq))

    for f in data.get("managed_files", []):
        exists = db.query(ManagedFile).filter(ManagedFile.intent_name == f["intent_name"], ManagedFile.title == f["title"]).one_or_none()
        if not exists:
            db.add(ManagedFile(**f))

    for a in data.get("action_links", []):
        exists = db.query(ActionLink).filter(ActionLink.intent_name == a["intent_name"], ActionLink.title == a["title"]).one_or_none()
        if not exists:
            db.add(ActionLink(**a))

    db.commit()
    return {"seed_path": str(path), "added_chunks": added_chunks}
