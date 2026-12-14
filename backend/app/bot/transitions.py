from sqlalchemy.orm import Session

from app.bot.faq import montar_texto_faq
from app.bot.horario_atendimento import dentro_do_horario
from app.bot.menu import montar_texto_menu
from app.models.conversa import EstadoConversa
from app.models.faq import Faq
from app.models.mensagem import Mensagem, Remetente, TipoMensagem
from app.models.setor import Setor
from app.providers.base import ProvedorWhatsApp
from app.routing.carteira import rotear


def enviar_e_registrar(db: Session, conversa, provedor: ProvedorWhatsApp, texto: str) -> None:
    """Envia uma mensagem automática do bot e grava no histórico (`mensagens`)
    como Remetente.BOT. Sem isso, o atendente que assume a conversa depois não
    via o que o bot já tinha perguntado/respondido — só a mensagem do cliente
    ficava salva (achado testando com um número real de verdade).
    """
    message_id = provedor.enviar_texto(conversa.contato.telefone, texto)
    db.add(
        Mensagem(
            conversa_id=conversa.id,
            evolution_message_id=message_id,
            remetente=Remetente.BOT.value,
            tipo=TipoMensagem.TEXTO.value,
            corpo=texto,
        )
    )


def tem_faq_ativa(db: Session) -> bool:
    return db.query(Faq.id).filter_by(ativo=True).first() is not None


def ir_para_menu_setor(db: Session, conversa, provedor: ProvedorWhatsApp) -> None:
    setores = db.query(Setor).filter_by(ativo=True).order_by(Setor.ordem).all()
    tem_faq = tem_faq_ativa(db)
    enviar_e_registrar(db, conversa, provedor, montar_texto_menu(setores, tem_faq=tem_faq))
    conversa.estado = EstadoConversa.ESCOLHENDO_SETOR.value
    conversa.contexto = {}


def ir_para_faq(db: Session, conversa, provedor: ProvedorWhatsApp) -> None:
    faqs = db.query(Faq).filter_by(ativo=True).order_by(Faq.ordem).all()
    conversa.estado = EstadoConversa.RESPONDENDO_FAQ.value
    conversa.contexto = {}
    enviar_e_registrar(db, conversa, provedor, montar_texto_faq(faqs))


def ir_para_fila(db: Session, conversa, provedor: ProvedorWhatsApp) -> None:
    setor = conversa.setor
    dentro = dentro_do_horario(setor.horarios) if setor else True

    atendente_designado, responsavel = (
        rotear(db, conversa.empresa_id, conversa.setor_id) if conversa.setor_id else (None, None)
    )
    conversa.atendente_id = atendente_designado.id if atendente_designado else None
    conversa.responsavel_sinalizado_id = (
        responsavel.id if (responsavel and responsavel is not atendente_designado) else None
    )
    conversa.estado = EstadoConversa.NA_FILA.value
    conversa.contexto = {}

    if dentro:
        texto = "Você está na fila de atendimento. Já vamos te responder."
    else:
        texto = (
            "Estamos fora do horário de atendimento agora. Sua mensagem foi "
            "registrada e você será atendido assim que possível."
        )
    enviar_e_registrar(db, conversa, provedor, texto)
