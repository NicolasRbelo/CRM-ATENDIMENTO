import logging

from app.bot.state_machine import avancar
from app.config import Settings
from app.db import get_session_factory
from app.extensions import emit_evento, salvar_status_whatsapp
from app.models.contato import Contato
from app.models.conversa import Conversa, EstadoConversa
from app.models.documento import Documento
from app.models.mensagem import Mensagem, Remetente
from app.providers.base import (
    EventoWhatsApp,
    ProvedorError,
    ProvedorWhatsApp,
    StatusConexao,
    TokenInvalidoError,
)
from app.providers.evolution_api import EvolutionApiProvider

logger = logging.getLogger(__name__)

# Settings "reais" usadas pelo worker em produção. Nos testes, `_build_provider`
# é monkeypatchado para devolver um fake direto, então este valor nem chega a
# ser usado — só a sessão de DB (via app.db.set_session_factory_for_tests) é
# de fato isolada para os testes.
_settings = Settings


def _build_provider(settings) -> ProvedorWhatsApp:
    return EvolutionApiProvider(
        base_url=settings.EVOLUTION_BASE_URL,
        api_key=settings.EVOLUTION_API_KEY,
        instance_name=settings.EVOLUTION_INSTANCE_NAME,
        webhook_secret_token=settings.WEBHOOK_SECRET_TOKEN,
    )


def processar_evento_whatsapp(payload: dict, token: str) -> None:
    """Job do RQ: roda fora do request do webhook (processo separado do worker).
    Idempotente pelo `evolution_message_id`. Não loga conteúdo de mensagem nem
    CPF/CNPJ (LGPD).
    """
    db = get_session_factory()()
    try:
        provedor = _build_provider(_settings)
        _processar(db, provedor, payload, token)
    finally:
        db.close()


def _processar(db, provedor: ProvedorWhatsApp, payload: dict, token: str) -> None:
    try:
        status = provedor.normalizar_evento_status(payload, token)
    except TokenInvalidoError:
        logger.warning("Webhook recebido com token inválido.")
        return
    except ProvedorError:
        logger.exception("Payload de webhook não pôde ser normalizado.")
        return

    if status is not None:
        _processar_status_conexao(status)
        return

    try:
        evento = provedor.normalizar_evento_recebido(payload, token)
    except TokenInvalidoError:
        logger.warning("Webhook recebido com token inválido.")
        return
    except ProvedorError:
        logger.exception("Payload de webhook não pôde ser normalizado.")
        return

    if evento is None:
        return  # evento que não interessa ao bot (ex: eco de SEND_MESSAGE)

    if db.query(Mensagem).filter_by(evolution_message_id=evento.message_id).first():
        return  # idempotência: webhook duplicado

    contato = _buscar_ou_criar_contato(db, evento)
    if contato is None:
        logger.info("Mensagem de número bloqueado ignorada.")
        return

    conversa = _buscar_ou_criar_conversa(db, contato.id)

    mensagem = Mensagem(
        conversa_id=conversa.id,
        evolution_message_id=evento.message_id,
        remetente=Remetente.CLIENTE.value,
        tipo=evento.tipo.upper(),
        corpo=evento.texto,
    )
    db.add(mensagem)
    db.flush()

    if evento.midia_referencia:
        _salvar_midia(db, provedor, conversa, mensagem, evento)

    avancar(db, conversa, evento, provedor)
    db.commit()

    if conversa.setor_id:
        emit_evento(
            "conversa_atualizada",
            {"conversa_id": conversa.id, "estado": conversa.estado},
            room=f"setor-{conversa.setor_id}",
        )


def _processar_status_conexao(status: StatusConexao) -> None:
    """Guarda o status da sessão do WhatsApp e avisa o painel em tempo real —
    tanto quando ela cai (rede fora do ar ou WhatsApp desconectou/bloqueou o
    número) quanto quando reconecta, pra o aviso sair da tela sozinho. Loga só
    o estado/motivo técnico — nunca conteúdo de mensagem nem CPF/CNPJ (LGPD),
    que nem existem nesse tipo de evento.
    """
    logger.warning(
        "Status da sessão do WhatsApp mudou: estado=%s motivo=%s", status.estado, status.motivo
    )
    salvar_status_whatsapp(status.estado, status.motivo)
    emit_evento(
        "whatsapp_status",
        {"estado": status.estado, "motivo": status.motivo},
        room=None,
    )


def _buscar_ou_criar_contato(db, evento: EventoWhatsApp) -> Contato | None:
    contato = db.query(Contato).filter_by(telefone=evento.telefone).first()
    if contato is not None and contato.bloqueado:
        # Número bloqueado pelo painel (suspeito/não-cliente): ignora
        # silenciosamente — nenhuma resposta do bot, nenhuma conversa nova.
        return None
    if contato is None:
        contato = Contato(telefone=evento.telefone, nome=evento.nome_contato)
        db.add(contato)
        db.flush()

    # Trava a linha do contato até o fim da transação (commit/rollback do
    # job). Hoje, com 1 worker, as mensagens já processam em sequência — mas
    # se escalar (`docker compose up -d --scale worker=3`, ver CLAUDE.md),
    # duas mensagens quase simultâneas do MESMO número podiam cair em workers
    # diferentes e cada um decidir criar sua própria conversa nova (nenhum via
    # a da outra ainda sem commit), partindo a conversa do cliente em duas e
    # fazendo o bot avançar o estado duas vezes em paralelo. O lock serializa
    # só esse contato — mensagens de contatos DIFERENTES continuam em
    # paralelo, sem perder a vantagem de escalar workers.
    db.query(Contato).filter_by(id=contato.id).with_for_update().first()
    return contato


def _buscar_ou_criar_conversa(db, contato_id: int) -> Conversa:
    conversa = (
        db.query(Conversa)
        .filter(
            Conversa.contato_id == contato_id,
            Conversa.estado != EstadoConversa.ENCERRADO.value,
        )
        .order_by(Conversa.id.desc())
        .first()
    )
    if conversa is None:
        conversa = Conversa(contato_id=contato_id, estado=EstadoConversa.NOVO.value, contexto={})
        db.add(conversa)
        db.flush()
    return conversa


def _salvar_midia(
    db, provedor: ProvedorWhatsApp, conversa: Conversa, mensagem: Mensagem, evento: EventoWhatsApp
) -> None:
    from app.storage.supabase_storage import build_storage

    try:
        midia = provedor.baixar_midia(evento.midia_referencia)
    except ProvedorError:
        logger.exception("Falha ao baixar mídia (mensagem_id=%s).", mensagem.id)
        return

    storage = build_storage(_settings)
    chave = f"conversas/{conversa.id}/mensagens/{mensagem.id}/{midia.nome_sugerido}"
    storage.salvar(chave, midia.conteudo, midia.mimetype)

    db.add(
        Documento(
            conversa_id=conversa.id,
            mensagem_id=mensagem.id,
            empresa_id=conversa.empresa_id,
            tipo=evento.tipo,
            nome_arquivo=midia.nome_sugerido,
            storage_key=chave,
        )
    )
