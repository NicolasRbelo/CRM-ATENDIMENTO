from sqlalchemy import Column, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin


class Carteira(TimestampMixin, Base):
    """Quem é o responsável (atendente) por uma empresa, dentro de um setor."""

    __tablename__ = "carteira"
    __table_args__ = (UniqueConstraint("empresa_id", "setor_id"),)

    id = Column(Integer, primary_key=True)
    empresa_id = Column(Integer, ForeignKey("empresas_clientes.id"), nullable=False)
    setor_id = Column(Integer, ForeignKey("setores.id"), nullable=False)
    atendente_id = Column(Integer, ForeignKey("atendentes.id"), nullable=False)

    empresa = relationship("EmpresaCliente", back_populates="carteiras")
    setor = relationship("Setor", back_populates="carteiras")
    atendente = relationship("Atendente", back_populates="carteiras")
