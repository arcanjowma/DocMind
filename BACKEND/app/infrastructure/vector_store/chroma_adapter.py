 
import uuid
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.config import settings
from .base import BaseVectorStore

class ChromaVectorStore(BaseVectorStore):
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PATH,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="docmind_documents",
            metadata={"description": "Documentos vetorizados da DocMind"}
        )

    def add_documents(
        self,
        chunks: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in range(len(chunks))]
        
        embeddings = None
        
        self.collection.add(
            ids=ids,
            documents=chunks,
            metadatas=metadatas,
            embeddings=embeddings
        )
        return ids

    def search(
        self,
        query_embedding: List[float],
        limit: int = 6,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        resultados = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where=filters
        )
        
        resposta = []
        if resultados["documents"] and resultados["documents"][0]:
            for doc, meta, dist in zip(
                resultados["documents"][0],
                resultados["metadatas"][0],
                resultados["distances"][0]
            ):
                resposta.append({
                    "documento": doc,
                    "metadata": meta,
                    "similarity": 1.0 - dist
                })
        return resposta

    def delete_by_document(self, document_id: str) -> bool:
        try:
            self.collection.delete(
                where={"document_id": document_id}
            )
            return True
        except Exception:
            return False
