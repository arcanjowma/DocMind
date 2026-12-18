from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List

class Settings(BaseSettings):
    SECRET_KEY: str = "mudar-para-uma-chave-secreta-muito-segura-e-aleatoria"
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "DocMind"
    VERSION: str = "1.0.0"

    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="allow"  # ← Isso resolve os erros de variáveis extras
    )


    VECTOR_STORE_PROVIDER: str = "chroma"
    CHROMA_URL: Optional[str] = "http://localhost:8000"
    CHROMA_PATH: str = "./chroma_db"
    QDRANT_URL: Optional[str] = None
    QDRANT_API_KEY: Optional[str] = None

    LLM_PROVIDER: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_API_KEY: Optional[str] = None
    DEEPSEEK_API_KEY: Optional[str] = None

    EMBEDDING_PROVIDER: str = "ollama"
    EMBEDDING_MODEL: str = "nomic-embed-text"
    EMBEDDING_DIMENSIONS: int = 768

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: List[str] = ["pdf"]

    CHUNK_SIZE: int = 1500
    CHUNK_OVERLAP: int = 300
    TOP_K_RESULTS: int = 6
    SIMILARITY_THRESHOLD: float = 0.45

settings = Settings()
