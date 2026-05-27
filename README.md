# Элион RAG MVP — виртуальный помощник ФБМФ МФТИ

Минимальный рабочий каркас MVP для ИИ-виджета «Элион»: FastAPI backend, ETL-индексация сайтов/документов, RAG-ответы с источниками, интерактивные карточки, простая админка Streamlit и встраиваемый JS-виджет.

## Что уже есть в каркасе

- `POST /api/chat` — вопрос пользователя → карточка ответа: текст, источники, файлы, кнопки, confidence, fallback.
- `POST /api/ingest/seed` — загрузка тестовой базы из `data/seed_documents.json`.
- `POST /api/ingest/url` — загрузка и разбиение одной веб-страницы на чанки.
- `POST /api/ingest/sitemap` — попытка загрузить URL из sitemap.xml.
- `GET /api/admin/stats` — статистика: число диалогов, fallback rate, топ вопросов.
- `POST /api/admin/files` — регистрация файла/документа для интента.
- `widget/elion-widget.js` — простой виджет для вставки на сайт.
- `admin_streamlit/admin.py` — простая админ-панель.
- Локальная SQLite-база, чтобы MVP запускался без PostgreSQL/Qdrant.

## Быстрый запуск без Docker

```bash
cd elion_rag_mvp/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Открыть:

- API: http://localhost:8000/docs
- health: http://localhost:8000/health
- demo widget: открыть файл `widget/demo.html` в браузере

Загрузить тестовую базу:

```bash
curl -X POST http://localhost:8000/api/ingest/seed
```

Проверить чат:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Какие документы есть для налогового вычета?"}'
```

## Docker Compose

```bash
cd elion_rag_mvp
cp .env.example .env
docker compose up --build
```

## Streamlit admin

```bash
cd elion_rag_mvp/admin_streamlit
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run admin.py
```

## Архитектура MVP

```text
web/widget -> FastAPI /api/chat
             -> Intent Router
             -> Retriever over SQLite chunks
             -> RAG Answer Builder / optional LLM
             -> Interactive Topic Card
             -> Chat History DB / Analytics

admin panel -> manage sources/files/FAQ -> SQLite settings
ETL         -> URL/sitemap/doc manifests -> chunks -> local index
```

## Следующий production-шаг

1. Заменить локальный lexical retriever на Qdrant + BGE-M3.
2. Добавить PostgreSQL вместо SQLite.
3. Добавить нормальный PDF/DOCX parser и загрузку файлов через UI.
4. Подключить LLM: YandexGPT / GigaChat / OpenRouter / локальный Qwen.
5. Сформировать Top-20 вопросов и измерить accuracy/fallback rate.
