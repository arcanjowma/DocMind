 
import os
import uuid
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
from app.config import settings
from app.infrastructure.database import SessionLocal
from app.infrastructure.models import Document
from .pdf_processor import extrair_texto_e_paginas
from .ocr_service import aplicar_ocr_se_necessario
from .rag_service import gerar_chunks_e_embeddings
from .embedding_service import get_embedding
from app.infrastructure.vector_store import get_vector_store

UPLOAD_PATH = Path(settings.UPLOAD_DIR)
UPLOAD_PATH.mkdir(exist_ok=True)

async def salvar_e_processar_pdf(
    arquivo: UploadFile,
    usuario_id: uuid.UUID,
    categoria_id: Optional[int] = None
) -> Document:
    doc_id = uuid.uuid4()
    extensao = arquivo.filename.split(".")[-1].lower()
    caminho_arquivo = UPLOAD_PATH / f"{doc_id}.{extensao}"
    
    with open(caminho_arquivo, "wb") as f:
        f.write(await arquivo.read())
    
    texto, paginas = extra
