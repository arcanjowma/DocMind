from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Conversa(Base):
    __tablename__ = "conversas"
    
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    titulo = Column(Text, default="Nova conversa")
    criada_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizada_em = Column(DateTime(timezone=True), onupdate=func.now())
    
    mensagens = relationship("Mensagem", back_populates="conversa", cascade="all, delete-orphan")


class Mensagem(Base):
    __tablename__ = "mensagens"
    
    id = Column(Integer, primary_key=True, index=True)
    conversa_id = Column(Integer, ForeignKey("conversas.id", ondelete="CASCADE"), nullable=False)
    remetente = Column(Text, nullable=False)  # "usuario" ou "assistente"
    conteudo = Column(Text, nullable=False)
    documento_id = Column(Integer, ForeignKey("documentos.id"), nullable=True)
    enviada_em = Column(DateTime(timezone=True), server_default=func.now())
    
    conversa = relationship("Conversa", back_populates="mensagens")

