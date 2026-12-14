from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin


class Documento(TimestampMixin, Base):
    __tablename__ = "documentos"

    id = Column(Integer, primary_key=True)
    conversa_id = Column(Integer, ForeignKey("conversas.id"), nullable=False)
    mensagem_id = Column(Integer, ForeignKey("mensagens.id"), nullable=False, unique=True)
    empresa_id = Column(Integer, ForeignKey("empresas_clientes.id"))

    tipo = Column(String(20), nullable=False)  # pdf, imagem, outro
    competencia = Column(String(7))  # "AAAA-MM", quando aplicável
    nome_arquivo = Column(String(255))
    storage_key = Column(String(500), nullable=False)

    conversa = relationship("Conversa")
    mensagem = relationship("Mensagem", back_populates="documento")
    empresa = relationship("EmpresaCliente")
