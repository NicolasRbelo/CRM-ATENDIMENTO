from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import Session, relationship

from app.db import Base
from app.models.base import TimestampMixin


class Atendente(TimestampMixin, Base):
    __tablename__ = "atendentes"

    id = Column(Integer, primary_key=True)
    nome = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    setor_id = Column(Integer, ForeignKey("setores.id"), nullable=False)
    online = Column(Boolean, nullable=False, default=False)
    max_simultaneos = Column(Integer, nullable=False, default=5)
    ativo = Column(Boolean, nullable=False, default=True)
    # Só admin vê/aciona a reconexão de emergência do WhatsApp no painel —
    # qualquer atendente logado já tem acesso ao resto (sem RBAC granular
    # ainda); essa ação é a única sensível o bastante pra justificar o campo.
    is_admin = Column(Boolean, nullable=False, default=False, server_default="false")

    setor = relationship("Setor", back_populates="atendentes")
    carteiras = relationship("Carteira", back_populates="atendente")

    def conversas_abertas(self, db: Session) -> int:
        from app.models.conversa import Conversa, EstadoConversa

        return (
            db.query(Conversa)
            .filter(
                Conversa.atendente_id == self.id,
                Conversa.estado == EstadoConversa.EM_ATENDIMENTO.value,
            )
            .count()
        )

    def __repr__(self) -> str:
        return f"<Atendente {self.email}>"
