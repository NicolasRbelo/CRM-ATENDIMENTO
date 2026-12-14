"""Popula um banco vazio com dados de exemplo para desenvolvimento.

Uso (dentro do container backend, ou localmente com DATABASE_URL configurado):
    python -m seeds.seed_dev
"""

from argon2 import PasswordHasher

from app.config import Settings
from app.db import get_session_factory, init_engine
from app.models import Atendente, Carteira, Contato, ContatoEmpresa, EmpresaCliente, Faq, Setor
from app.models.setor import SETORES_PADRAO

HORARIO_COMERCIAL = {
    "seg": ["08:00", "18:00"],
    "ter": ["08:00", "18:00"],
    "qua": ["08:00", "18:00"],
    "qui": ["08:00", "18:00"],
    "sex": ["08:00", "17:00"],
    "sab": None,
    "dom": None,
}

_ph = PasswordHasher()


def seed() -> None:
    init_engine(Settings.DATABASE_URL)
    db = get_session_factory()()
    try:
        if db.query(Setor).first():
            print("Banco já tem dados — nada a fazer.")
            return

        setores_por_codigo = {}
        for ordem, dados in enumerate(SETORES_PADRAO):
            setor = Setor(
                codigo=dados["codigo"],
                nome=dados["nome"],
                especial=dados["especial"],
                ordem=ordem,
                horarios=HORARIO_COMERCIAL,
            )
            db.add(setor)
            setores_por_codigo[dados["codigo"]] = setor
        db.flush()

        empresa = EmpresaCliente(
            cnpj="12345678000190",
            razao_social="Padaria Pão Quente Ltda",
            nome_fantasia="Padaria Pão Quente",
        )
        db.add(empresa)
        db.flush()

        contato = Contato(telefone="5511999990000", nome="Maria Silva")
        db.add(contato)
        db.flush()
        db.add(ContatoEmpresa(contato_id=contato.id, empresa_id=empresa.id, papel="sócia"))

        atendente_fiscal = Atendente(
            nome="Ana Fiscal",
            email="ana.fiscal@escritorio.com.br",
            senha_hash=_ph.hash("troque-esta-senha"),
            setor_id=setores_por_codigo["fiscal"].id,
            online=True,
            is_admin=True,
        )
        atendente_dp = Atendente(
            nome="Bruno DP",
            email="bruno.dp@escritorio.com.br",
            senha_hash=_ph.hash("troque-esta-senha"),
            setor_id=setores_por_codigo["dp"].id,
            online=False,
        )
        db.add_all([atendente_fiscal, atendente_dp])
        db.flush()

        db.add(
            Carteira(
                empresa_id=empresa.id,
                setor_id=setores_por_codigo["fiscal"].id,
                atendente_id=atendente_fiscal.id,
            )
        )

        db.add_all(
            [
                Faq(
                    pergunta="Qual o horário de atendimento?",
                    resposta="Atendemos de segunda a quinta das 8h às 18h e sexta das 8h às 17h.",
                    ordem=0,
                ),
                Faq(
                    pergunta="Como peço a 2ª via de uma guia?",
                    resposta=(
                        "Essa opção ainda não está disponível por aqui — fale com seu "
                        "analista no menu principal que ele te envia a 2ª via."
                    ),
                    ordem=1,
                ),
            ]
        )

        db.commit()
        print(
            f"Seed concluído: 1 empresa, 1 contato, {len(SETORES_PADRAO)} setores, "
            "2 atendentes (1 admin), 1 carteira, 2 FAQs."
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
