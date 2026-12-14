from sqlalchemy import Boolean, Column, Integer, String
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin


class EmpresaCliente(TimestampMixin, Base):
    __tablename__ = "empresas_clientes"

    id = Column(Integer, primary_key=True)
    cnpj = Column(String(14), unique=True, nullable=False, index=True)
    razao_social = Column(String(255), nullable=False)
    nome_fantasia = Column(String(255))
    ativo = Column(Boolean, nullable=False, default=True)

    contatos = relationship("ContatoEmpresa", back_populates="empresa")
    carteiras = relationship("Carteira", back_populates="empresa")

    def __repr__(self) -> str:
        return f"<EmpresaCliente {self.cnpj} {self.razao_social!r}>"
