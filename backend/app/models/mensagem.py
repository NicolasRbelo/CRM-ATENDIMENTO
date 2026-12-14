import enum

from sqlalchemy import Column, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin


class Remetente(str, enum.Enum):
    CLIENTE = "CLIENTE"
    BOT = "BOT"
    ATENDENTE = "ATENDENTE"


class TipoMensagem(str, enum.Enum):
    TEXTO = "TEXTO"
    IMAGEM = "IMAGEM"
    DOCUMENTO = "DOCUMENTO"
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"


class Mensagem(TimestampMixin, Base):
    __tablename__ = "mensagens"
    __table_args__ = (
        UniqueConstraint("evolution_message_id", name="uq_mensagens_evolution_message_id"),
    )

    id = Column(Integer, primary_key=True)
    conversa_id = Column(Integer, ForeignKey("conversas.id"), nullable=False)
    atendente_id = Column(Integer, ForeignKey("atendentes.id"))

    # ID que o Evolution Go atribui à mensagem — chave de idempotência do webhook.
    # Nulo para mensagens só persistidas localmente antes do envio confirmar.
    evolution_message_id = Column(String(100), index=True)

    remetente = Column(String(20), nullable=False)
    tipo = Column(String(20), nullable=False, default=TipoMensagem.TEXTO.value)
    corpo = Column(Text)

    conversa = relationship("Conversa", back_populates="mensagens")
    documento = relationship("Documento", back_populates="mensagem", uselist=False)

    def __repr__(self) -> str:
        return f"<Mensagem {self.id} {self.remetente} conversa={self.conversa_id}>"
