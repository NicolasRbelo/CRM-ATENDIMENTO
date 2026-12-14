from sqlalchemy.orm import Session

from app.bot.faq import eh_opcao_voltar, interpretar_escolha_faq, montar_texto_faq
from app.bot.transitions import enviar_e_registrar, ir_para_menu_setor
from app.models.faq import Faq
from app.providers.base import EventoWhatsApp, ProvedorWhatsApp


def tratar(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp, agora=None
) -> None:
    faqs = db.query(Faq).filter_by(ativo=True).order_by(Faq.ordem).all()
    resposta = evento.texto or ""

    if eh_opcao_voltar(resposta):
        ir_para_menu_setor(db, conversa, provedor)
        return

    faq = interpretar_escolha_faq(resposta, faqs)
    if faq is None:
        enviar_e_registrar(db, conversa, provedor, "Não entendi. " + montar_texto_faq(faqs))
        return

    enviar_e_registrar(db, conversa, provedor, faq.resposta)
    enviar_e_registrar(
        db, conversa, provedor, "Mais alguma dúvida? " + montar_texto_faq(faqs)
    )
