from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin


class Contato(TimestampMixin, Base):
    __tablename__ = "contatos"

    id = Column(Integer, primary_key=True)
    telefone = Column(String(20), unique=True, nullable=False, index=True)
    nome = Column(String(255))

    # Número suspeito/não-cliente bloqueado pelo painel: o bot ignora
    # silenciosamente qualquer mensagem nova desse contato (nenhuma resposta,
    # nenhuma conversa nova) — ver app/jobs/tasks.py::_buscar_ou_criar_contato.
    bloqueado = Column(Boolean, nullable=False, default=False, server_default="false")

    empresas = relationship("ContatoEmpresa", back_populates="contato")
    conversas = relationship("Conversa", back_populates="contato")

    def __repr__(self) -> str:
        return f"<Contato {self.telefone} {self.nome!r}>"


class ContatoEmpresa(Base):
    __tablename__ = "contato_empresa"
    __table_args__ = (UniqueConstraint("contato_id", "empresa_id"),)

    id = Column(Integer, primary_key=True)
    contato_id = Column(Integer, ForeignKey("contatos.id"), nullable=False)
    empresa_id = Column(Integer, ForeignKey("empresas_clientes.id"), nullable=False)
    papel = Column(String(100))  # ex: "sócio", "financeiro" — texto livre por ora

    contato = relationship("Contato", back_populates="empresas")
    empresa = relationship("EmpresaCliente", back_populates="contatos")
