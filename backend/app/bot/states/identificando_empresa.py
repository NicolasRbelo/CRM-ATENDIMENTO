from sqlalchemy.orm import Session

from app.bot.transitions import enviar_e_registrar, ir_para_fila, ir_para_menu_setor
from app.models.contato import ContatoEmpresa
from app.models.conversa import EstadoConversa
from app.models.empresa import EmpresaCliente
from app.models.setor import Setor
from app.providers.base import EventoWhatsApp, ProvedorWhatsApp

_MAX_TENTATIVAS_CNPJ = 3


def tratar(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp, agora=None
) -> None:
    if conversa.estado == EstadoConversa.NOVO.value:
        empresas_vinculadas = [ce.empresa for ce in conversa.contato.empresas]
        if len(empresas_vinculadas) == 1:
            conversa.empresa_id = empresas_vinculadas[0].id
            ir_para_menu_setor(db, conversa, provedor)
            return
        if len(empresas_vinculadas) > 1:
            _perguntar_qual_empresa(db, conversa, provedor, empresas_vinculadas)
            return
        _perguntar_cnpj(db, conversa, provedor)
        return

    # Já estávamos em IDENTIFICANDO_EMPRESA: esta mensagem é a resposta do cliente.
    contexto = conversa.contexto or {}
    if contexto.get("empresas_candidatas"):
        _processar_escolha_empresa(db, conversa, evento, provedor)
    else:
        _processar_resposta_cnpj(db, conversa, evento, provedor)


def _perguntar_cnpj(db: Session, conversa, provedor: ProvedorWhatsApp) -> None:
    texto = (
        "Não encontramos seu cadastro. Envie o CNPJ da empresa (só números) "
        "ou digite *quero ser cliente*."
    )
    enviar_e_registrar(db, conversa, provedor, texto)
    conversa.estado = EstadoConversa.IDENTIFICANDO_EMPRESA.value
    conversa.contexto = {"tentativas_cnpj": 0}


def _perguntar_qual_empresa(
    db: Session, conversa, provedor: ProvedorWhatsApp, empresas: list[EmpresaCliente]
) -> None:
    linhas = ["Encontramos mais de uma empresa vinculada a este número. Qual delas?"]
    for i, empresa in enumerate(empresas, start=1):
        linhas.append(f"{i}. {empresa.razao_social}")
    enviar_e_registrar(db, conversa, provedor, "\n".join(linhas))
    conversa.estado = EstadoConversa.IDENTIFICANDO_EMPRESA.value
    conversa.contexto = {"empresas_candidatas": [e.id for e in empresas]}


def _processar_escolha_empresa(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp
) -> None:
    candidatas = conversa.contexto["empresas_candidatas"]
    escolha = (evento.texto or "").strip()
    if not escolha.isdigit() or not (1 <= int(escolha) <= len(candidatas)):
        enviar_e_registrar(db, conversa, provedor, f"Digite um número de 1 a {len(candidatas)}.")
        return
    conversa.empresa_id = candidatas[int(escolha) - 1]
    conversa.contexto = {}
    ir_para_menu_setor(db, conversa, provedor)


def _rotear_quero_ser_cliente(db: Session, conversa, provedor: ProvedorWhatsApp) -> None:
    setor = db.query(Setor).filter_by(codigo="quero_ser_cliente").first()
    conversa.setor_id = setor.id if setor else None
    conversa.contexto = {}
    ir_para_fila(db, conversa, provedor)


def _processar_resposta_cnpj(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp
) -> None:
    texto = (evento.texto or "").strip().lower()

    if "quero ser cliente" in texto:
        _rotear_quero_ser_cliente(db, conversa, provedor)
        return

    cnpj = "".join(ch for ch in texto if ch.isdigit())
    empresa = db.query(EmpresaCliente).filter_by(cnpj=cnpj).first() if len(cnpj) == 14 else None

    if empresa is None:
        tentativas = conversa.contexto.get("tentativas_cnpj", 0) + 1
        if tentativas >= _MAX_TENTATIVAS_CNPJ:
            enviar_e_registrar(
                db,
                conversa,
                provedor,
                "Não conseguimos localizar o CNPJ. Vamos te conectar com nosso time comercial.",
            )
            _rotear_quero_ser_cliente(db, conversa, provedor)
            return
        conversa.contexto = {"tentativas_cnpj": tentativas}
        enviar_e_registrar(
            db,
            conversa,
            provedor,
            "CNPJ não encontrado. Confira o número ou digite *quero ser cliente*.",
        )
        return

    db.add(ContatoEmpresa(contato_id=conversa.contato_id, empresa_id=empresa.id))
    conversa.empresa_id = empresa.id
    conversa.contexto = {}
    ir_para_menu_setor(db, conversa, provedor)
