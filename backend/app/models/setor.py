from sqlalchemy import JSON, Boolean, Column, Integer, String
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.base import TimestampMixin

# Setores iniciais do escritório, na ordem em que aparecem no menu numerado.
# "especial=True" marca os dois itens que não são setores de carteira no sentido
# fiscal/contábil, mas opções de menu com fluxo próprio (ver app/bot/states).
SETORES_PADRAO = [
    {"codigo": "fiscal", "nome": "Fiscal", "especial": False},
    {"codigo": "dp", "nome": "Departamento Pessoal", "especial": False},
    {"codigo": "contabil", "nome": "Contábil", "especial": False},
    {"codigo": "societario", "nome": "Societário", "especial": False},
    {"codigo": "financeiro", "nome": "Financeiro", "especial": False},
    {"codigo": "irpf", "nome": "Imposto de Renda PF", "especial": False},
    {"codigo": "quero_ser_cliente", "nome": "Quero ser cliente", "especial": True},
    {"codigo": "falar_com_analista", "nome": "Falar com meu analista", "especial": True},
    # Selecionável só por quem já tem empresa identificada (menu de
    # ESCOLHENDO_SETOR) — cai na fila como qualquer outro setor e é atendido
    # por uma pessoa, nunca resolvido só pelo bot.
    {"codigo": "deixar_de_ser_cliente", "nome": "Deixar de ser cliente", "especial": True},
]


class Setor(TimestampMixin, Base):
    __tablename__ = "setores"

    id = Column(Integer, primary_key=True)
    codigo = Column(String(50), unique=True, nullable=False)
    nome = Column(String(100), unique=True, nullable=False)
    especial = Column(Boolean, nullable=False, default=False)
    ativo = Column(Boolean, nullable=False, default=True)
    ordem = Column(Integer, nullable=False, default=0)

    # {"seg": ["08:00", "18:00"], "ter": [...], ..., "sab": null, "dom": null}
    horarios = Column(JSON, nullable=False, default=dict)

    atendentes = relationship("Atendente", back_populates="setor")
    carteiras = relationship("Carteira", back_populates="setor")

    def __repr__(self) -> str:
        return f"<Setor {self.codigo}>"
