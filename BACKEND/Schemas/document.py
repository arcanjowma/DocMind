 
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional

class DocumentUpload(BaseModel):
    categoria_id: Optional[int] = None

class DocumentResponse(BaseModel):
    id: UUID
    nome: str
    categoria_id: Optional[int]
    tamanho: int
    paginas: int
    status_processamento: str
    data_upload: datetime

    class Config:
        from_attributes = True
