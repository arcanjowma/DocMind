import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, Boolean, DateTime, ForeignKey, BigInteger, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.infrastructure.database import Base
import enum

class PerfilUsuario(str, enum.Enum):
    ADMIN = "admin"
    SUPERVISOR = "supervisor"
    OPERADOR = "operador"
    VISITANTE = "visitante"

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    perfil = Column(Enum(PerfilUsuario), default=PerfilUsuario.VISITANTE)
    ativo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    documentos = relationship("Document", back_populates="usuario")
    conversas = relationship("Conversation", back_populates="usuario")

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    nome = Column(String(100), unique=True, nullable=False)
    documentos = relationship("Document", back_populates="categoria")

class Document(Base):
    __tablename__ = "documents"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome = Column(String(255), nullable=False)
    caminho = Column(String(500), nullable=False)
    categoria_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    usuario_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    tamanho = Column(BigInteger, nullable=False)
    paginas = Column(Integer, default=0)
    status_processamento = Column(String(50), default="pendente")
    data_upload = Column(DateTime, default=datetime.utcnow)
    categoria = relationship("Category", back_populates="documentos")
    usuario = relationship("User", back_populates="documentos")

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    titulo = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    usuario = relationship("User", back_populates="conversas")
    mensagens = relationship("Message", back_populates="conversa", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversa_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"))
    pergunta = Column(Text, nullable=False)
    resposta = Column(Text, nullable=False)
    fontes = Column(JSONB, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    conversa = relationship("Conversation", back_populates="mensagens")
