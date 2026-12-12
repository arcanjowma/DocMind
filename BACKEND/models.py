 
# models.py
from datetime import datetime  
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    ativo = Column(Boolean, default=True)
    data_criacao = Column(DateTime, default=datetime.utcnow)

    
    documentos = relationship("Documento", back_populates="usuario", cascade="all, delete-orphan")
    conversas = relationship("Conversa", back_populates="usuario", cascade="all, delete-orphan")
    categorias = relationship("Categoria", back_populates="usuario", cascade="all, delete-orphan")  # ✅ Adicione AQUI dentro da classe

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


class Conversa(Base):
    __tablename__ = "conversas"
    
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(255), default="Nova Conversa")
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    data_criacao = Column(DateTime, default=datetime.utcnow)
    
    usuario = relationship("Usuario", back_populates="conversas")
    mensagens = relationship("Mensagem", back_populates="conversa", cascade="all, delete-orphan")

class Mensagem(Base):
    __tablename__ = "mensagens"
    
    id = Column(Integer, primary_key=True, index=True)
    conversa_id = Column(Integer, ForeignKey("conversas.id"), nullable=False)
    pergunta = Column(Text, nullable=False)
    resposta = Column(Text, nullable=False)
    documentos_referenciados = Column(Text)
    data = Column(DateTime, default=datetime.utcnow)
    
    conversa = relationship("Conversa", back_populates="mensagens")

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


