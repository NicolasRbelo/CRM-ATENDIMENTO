import enum

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin


class EstadoConversa(str, enum.Enum):
    NOVO = "NOVO"
    IDENTIFICANDO_EMPRESA = "IDENTIFICANDO_EMPRESA"
    ESCOLHENDO_SETOR = "ESCOLHENDO_SETOR"
    RESPONDENDO_FAQ = "RESPONDENDO_FAQ"
    NA_FILA = "NA_FILA"
    EM_ATENDIMENTO = "EM_ATENDIMENTO"
    ENCERRADO = "ENCERRADO"


class Conversa(TimestampMixin, Base):
    __tablename__ = "conversas"

    id = Column(Integer, primary_key=True)
    contato_id = Column(Integer, ForeignKey("contatos.id"), nullable=False)
    empresa_id = Column(Integer, ForeignKey("empresas_clientes.id"))
    setor_id = Column(Integer, ForeignKey("setores.id"))
    atendente_id = Column(Integer, ForeignKey("atendentes.id"))

    # Quando a conversa cai na fila do setor porque o responsável da carteira está
    # offline, guardamos aqui quem é esse responsável, para o painel sinalizar.
    responsavel_sinalizado_id = Column(Integer, ForeignKey("atendentes.id"))

    estado = Column(String(30), nullable=False, default=EstadoConversa.NOVO.value, index=True)

    # Dados transitórios da máquina de estados (ex: candidatas a empresa durante a
    # identificação, texto do menu já enviado, etc). Não é histórico — isso fica em
    # `mensagens`.
    contexto = Column(JSON, nullable=False, default=dict)

    encerrado_em = Column(DateTime(timezone=True))

    contato = relationship("Contato", back_populates="conversas")
    empresa = relationship("EmpresaCliente")
    setor = relationship("Setor")
    atendente = relationship("Atendente", foreign_keys=[atendente_id])
    responsavel_sinalizado = relationship("Atendente", foreign_keys=[responsavel_sinalizado_id])
    mensagens = relationship("Mensagem", back_populates="conversa", order_by="Mensagem.criado_em")

    def __repr__(self) -> str:
        return f"<Conversa {self.id} estado={self.estado}>"
