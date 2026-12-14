from sqlalchemy import Boolean, Column, Integer, String, Text

from app.db import Base
from app.models.base import TimestampMixin


class Faq(TimestampMixin, Base):
    """Pergunta frequente respondida pelo próprio bot, sem consumir atendente —
    ver app/bot/states/respondendo_faq.py."""

    __tablename__ = "faqs"

    id = Column(Integer, primary_key=True)
    pergunta = Column(String(255), nullable=False)
    resposta = Column(Text, nullable=False)
    ativo = Column(Boolean, nullable=False, default=True, server_default="true")
    ordem = Column(Integer, nullable=False, default=0)

    def __repr__(self) -> str:
        return f"<Faq {self.pergunta!r}>"
