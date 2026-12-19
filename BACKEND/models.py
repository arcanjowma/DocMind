 
from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from base import Base

class ResetSenha(Base):
    __tablename__ = "reset_senha"
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"))
    token = Column(String, unique=True, index=True, nullable=False)
    criado_em = Column(DateTime, default=datetime.utcnow)
    expira_em = Column(DateTime, nullable=False)
    usado_em = Column(DateTime, nullable=True)
    
    usuario = relationship("Usuario")


class Usuario(Base):
    __tablename__ = "usuarios"
    
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    ativo = Column(Boolean, default=True)
    data_criacao = Column(DateTime, default=datetime.utcnow)

    is_admin = Column(Boolean, default=False)
    
    documentos = relationship("Documento", back_populates="usuario", cascade="all, delete-orphan")
    conversas = relationship("Conversa", back_populates="usuario", cascade="all, delete-orphan")
    categorias = relationship("Categoria", back_populates="usuario", cascade="all, delete-orphan")  # ✅ Adicione AQUI dentro da classe


class LogAuditoria(Base):
    __tablename__ = "logs_auditoria"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    usuario_nome = Column(String, nullable=False)
    usuario_email = Column(String, nullable=False)
    acao = Column(String(100), nullable=False)
    modulo = Column(String(50), nullable=False)
    detalhes = Column(JSON, nullable=True)
    ip = Column(String(50), nullable=True)
    user_agent = Column(Text, nullable=True)
    data_acao = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario")


class Documento(Base):
    __tablename__ = "documentos"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(255), nullable=True)  # ✅ Adicionado
    nome_arquivo = Column(String(255), nullable=False)
    arquivo_caminho = Column(String(500), nullable=False)
    tamanho = Column(Integer)
    paginas = Column(Integer)
    resumo = Column(Text)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias.id"))
    conteudo = Column(Text, nullable=True)
    arquivo_url = Column(String(1000), nullable=True)
    cloudinary_public_id = Column(String(255), nullable=True)
    status = Column(String(30), default="pendente", nullable=False)
    processado = Column(Boolean, default=False)
    data_criacao = Column(DateTime(timezone=True), server_default=func.now())

    acessos = Column(Integer, default=0, nullable=False)
    
    usuario = relationship("Usuario", back_populates="documentos")
    categoria = relationship("Categoria", back_populates="documentos")




class ParteDocumento(Base):
    __tablename__ = "partes_documento"
    
    id = Column(Integer, primary_key=True, index=True)
    documento_id = Column(Integer, ForeignKey("documentos.id"), nullable=False)
    conteudo = Column(Text, nullable=False)
    pagina = Column(Integer)
    indice = Column(Integer)
    documento = relationship("Documento")


class Categoria(Base):
    __tablename__ = "categorias"
    
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    descricao = Column(Text, nullable=True)
    cor = Column(String(7), default="#667eea")
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    data_criacao = Column(DateTime, default=datetime.utcnow)
    
    usuario = relationship("Usuario", back_populates="categorias")
    documentos = relationship("Documento", back_populates="categoria")


