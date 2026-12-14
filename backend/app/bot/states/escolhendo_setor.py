from sqlalchemy.orm import Session

from app.bot.menu import eh_opcao_faq, interpretar_escolha, montar_texto_menu
from app.bot.transitions import enviar_e_registrar, ir_para_faq, ir_para_fila, tem_faq_ativa
from app.models.setor import Setor
from app.providers.base import EventoWhatsApp, ProvedorWhatsApp


def tratar(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp, agora=None
) -> None:
    setores = db.query(Setor).filter_by(ativo=True).order_by(Setor.ordem).all()
    resposta = evento.texto or ""
    tem_faq = tem_faq_ativa(db)

    if tem_faq and eh_opcao_faq(resposta, setores):
        ir_para_faq(db, conversa, provedor)
        return

    setor = interpretar_escolha(resposta, setores)

    if setor is None:
        enviar_e_registrar(
            db,
            conversa,
            provedor,
            "Não entendi sua resposta. " + montar_texto_menu(setores, tem_faq=tem_faq),
        )
        return

    conversa.setor_id = setor.id
    ir_para_fila(db, conversa, provedor)
