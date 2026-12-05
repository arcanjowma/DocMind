 
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List

# ======================================
# USUÁRIO
# ======================================
class UsuarioBase(BaseModel):
    nome: str
    email: EmailStr

class UsuarioCreate(UsuarioBase):
    senha: str

class UsuarioResponse(UsuarioBase):
    id: int
    ativo: bool
    data_criacao: datetime
    
    model_config = {"from_attributes": True}

# ======================================
# TOKEN
# ======================================
# Categoria
class CategoriaBase(BaseModel):
    nome: str
    descricao: Optional[str] = None
    cor: str = "#667eea"  # ✅ Cor padrão

class CategoriaCreate(CategoriaBase):
    pass

class CategoriaUpdate(BaseModel):
    nome: Optional[str] = None
    descricao: Optional[str] = None
    cor: Optional[str] = None

class CategoriaResponse(CategoriaBase):
    id: int
    usuario_id: int
    data_criacao: datetime
    
    model_config = {"from_attributes": True}



# ======================================
# DOCUMENTO
# ======================================
class DocumentoBase(BaseModel):
    titulo: str
    categoria_id: Optional[int] = None

class DocumentoResponse(DocumentoBase):
    id: int
    nome_arquivo: str
    tamanho: Optional[int]
    paginas: Optional[int]
    processado: bool
    data_criacao: datetime
    
    model_config = {"from_attributes": True}

# ======================================
# MENSAGEM E CONVERSA
# ======================================
class MensagemCreate(BaseModel):
    pergunta: str
    conversa_id: Optional[int] = None

class MensagemResponse(BaseModel):
    id: int
    pergunta: str
    resposta: str
    data: datetime
    
    model_config = {"from_attributes": True}

class ConversaResponse(BaseModel):
    id: int
    titulo: str
    data_criacao: datetime
    mensagens: List[MensagemResponse] = []
    
    model_config = {"from_attributes": True}


from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


# ✅ Para criar um usuário
class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    senha: str


# ✅ Para retornar dados do usuário (sem a senha!)
class UsuarioResponse(BaseModel):
    id: int
    nome: str
    email: str
    data_criacao: datetime
    
    class Config:
        from_attributes = True  # ← Converte objetos do SQLAlchemy automaticamente


# Categoria
class CategoriaBase(BaseModel):
    nome: str
    descricao: Optional[str] = None
    cor: str = "#667eea"

class CategoriaCreate(CategoriaBase):
    pass

class CategoriaUpdate(BaseModel):
    nome: Optional[str] = None
    descricao: Optional[str] = None
    cor: Optional[str] = None

class CategoriaResponse(CategoriaBase):
    id: int
    data_criacao: datetime
    
    model_config = {"from_attributes": True}

# Atualize DocumentoResponse para incluir categoria
class DocumentoResponse(BaseModel):
    id: int
    nome_arquivo: str
    caminho_arquivo: str
    tipo_arquivo: Optional[str]
    tamanho: Optional[int]
    data_criacao: datetime
    usuario_id: int
    categoria: Optional[CategoriaResponse] = None  # ← adicione esta linha
    
    model_config = {"from_attributes": True}

    # Token
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

