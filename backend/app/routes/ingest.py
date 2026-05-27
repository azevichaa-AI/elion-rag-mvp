from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..config import get_settings
from ..db import get_db
from ..schemas import IngestSitemapRequest, IngestUrlRequest
from ..services.etl import ingest_seed, ingest_url, read_sitemap_urls

router = APIRouter(prefix="/api/ingest", tags=["ingest"])
settings = get_settings()


@router.post("/seed")
def seed(db: Session = Depends(get_db)):
    try:
        return ingest_seed(db, settings.seed_data_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/url")
def url(req: IngestUrlRequest, db: Session = Depends(get_db)):
    try:
        return ingest_url(db, req.url, req.source_group, req.max_chunks)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/sitemap")
def sitemap(req: IngestSitemapRequest, db: Session = Depends(get_db)):
    try:
        urls = read_sitemap_urls(req.sitemap_url, limit=req.limit)
        results = []
        for u in urls:
            try:
                results.append(ingest_url(db, u, req.source_group, max_chunks=20))
            except Exception as exc:
                results.append({"url": u, "error": str(exc)})
        return {"sitemap_url": req.sitemap_url, "total_urls": len(urls), "results": results}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
