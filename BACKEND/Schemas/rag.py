 
from pydantic import BaseModel
from typing import List, Optional

class PerguntaRequest(BaseModel):
    pergunta: str
    categoria_id: Optional[int] = None
    documento_id: Optional[str] = None

class Fonte(BaseModel):
    documento: str
    pagina: str
    trecho: str

class RespostaResponse(BaseModel):
    resposta: str
    fontes: List[Fonte] = []
