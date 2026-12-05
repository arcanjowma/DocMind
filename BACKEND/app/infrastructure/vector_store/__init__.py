 
from .base import BaseVectorStore
from .chroma_adapter import ChromaVectorStore
from .qdrant_adapter import QdrantVectorStore
from app.config import settings

def get_vector_store():
    if settings.VECTOR_STORE_PROVIDER == "chroma":
        return ChromaVectorStore()
    elif settings.VECTOR_STORE_PROVIDER == "qdrant":
        return QdrantVectorStore()
    else:
        raise ValueError(f"Provedor não suportado: {settings.VECTOR_STORE_PROVIDER}")

__all__ = ["BaseVectorStore", "ChromaVectorStore", "QdrantVectorStore", "get_vector_store"]
