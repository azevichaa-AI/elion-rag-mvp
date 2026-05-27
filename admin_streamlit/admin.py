import requests
import pandas as pd
import streamlit as st

API_BASE = st.sidebar.text_input("API URL", "http://localhost:8000")

st.set_page_config(page_title="Элион Admin MVP", layout="wide")
st.title("Элион Admin MVP")

page = st.sidebar.radio("Раздел", ["Статистика", "Проверка чата", "Индексация", "Файлы", "Кнопки"])


def api_get(path):
    return requests.get(API_BASE + path, timeout=20).json()


def api_post(path, payload=None):
    return requests.post(API_BASE + path, json=payload or {}, timeout=60).json()


if page == "Статистика":
    data = api_get("/api/admin/stats")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Диалогов за 30 дней", data.get("dialogs_30d", 0))
    c2.metric("Fallback rate", data.get("fallback_rate_30d", 0))
    c3.metric("Чанков", data.get("chunks_total", 0))
    c4.metric("Файлов", data.get("files_total", 0))

    st.subheader("Топ вопросов")
    st.dataframe(pd.DataFrame(data.get("top_questions", [])), use_container_width=True)
    st.subheader("Слепые зоны")
    st.dataframe(pd.DataFrame(data.get("blind_spots", [])), use_container_width=True)

elif page == "Проверка чата":
    q = st.text_area("Вопрос пользователя", "Какие документы есть для налогового вычета?")
    if st.button("Спросить"):
        st.json(api_post("/api/chat", {"message": q}))

elif page == "Индексация":
    st.subheader("Seed база")
    if st.button("Загрузить seed_documents.json"):
        st.json(api_post("/api/ingest/seed"))

    st.subheader("Одна страница")
    url = st.text_input("URL", "https://biomed-mipt.ru/")
    group = st.text_input("source_group", "admission")
    if st.button("Индексировать URL"):
        st.json(api_post("/api/ingest/url", {"url": url, "source_group": group, "max_chunks": 25}))

    st.subheader("Sitemap")
    sitemap = st.text_input("sitemap.xml", "https://biomed-mipt.ru/sitemap.xml")
    limit = st.number_input("Лимит URL", min_value=1, max_value=100, value=10)
    if st.button("Индексировать sitemap"):
        st.json(api_post("/api/ingest/sitemap", {"sitemap_url": sitemap, "source_group": group, "limit": int(limit)}))

elif page == "Файлы":
    st.subheader("Зарегистрировать файл/документ")
    intent = st.text_input("intent_name", "tax_deduction")
    title = st.text_input("Название", "Заявление на справку о стоимости")
    file_url = st.text_input("URL файла", "https://disk.yandex.ru/d/uv7_Ej_LpLQl5Q")
    mime = st.text_input("MIME", "application/pdf")
    if st.button("Добавить файл"):
        st.json(api_post("/api/admin/files", {"intent_name": intent, "title": title, "file_url": file_url, "mime_type": mime}))
    st.subheader("Текущие файлы")
    try:
        st.dataframe(pd.DataFrame(api_get("/api/admin/files")), use_container_width=True)
    except Exception as exc:
        st.warning(str(exc))

elif page == "Кнопки":
    st.subheader("Добавить кнопку действия")
    intent = st.text_input("intent_name", "admission")
    title = st.text_input("Текст кнопки", "Открыть раздел бакалавриата")
    url = st.text_input("URL", "https://biomed-mipt.ru/bakalavriat")
    if st.button("Добавить кнопку"):
        st.json(api_post("/api/admin/actions", {"intent_name": intent, "title": title, "url": url}))
