from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Elion RAG MVP"
    database_url: str = "sqlite:///./storage/elion.db"
    seed_data_path: str = "../data/seed_documents.json"
    sources_path: str = "../data/sources.yaml"
    documents_manifest_path: str = "../data/documents_manifest.json"
    enable_llm: bool = False
    openrouter_api_key: str = ""
    openrouter_model: str = "qwen/qwen3-14b:free"
    chat_fallback_manager_text: str = "Я не нашёл точной информации в базе. Могу передать вопрос менеджеру или уточнить запрос."
    min_confidence: float = 0.18

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
