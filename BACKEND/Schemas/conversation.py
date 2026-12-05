 
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import List, Optional

class ConversationCreate(BaseModel):
    titulo: str

class ConversationResponse(BaseModel):
    id: UUID
    titulo: str
    created_at: datetime

    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    pergunta: str

class MessageResponse(BaseModel):
    id: UUID
    pergunta: str
    resposta: str
    fontes: Optional[List[dict]] = None
    timestamp: datetime

    class Config:
        from_attributes = True
