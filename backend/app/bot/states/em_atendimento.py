from sqlalchemy.orm import Session

from app.providers.base import EventoWhatsApp, ProvedorWhatsApp


def tratar(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp, agora=None
) -> None:
    """Um atendente humano já assumiu a conversa (painel, Fase 2). O bot não
    interfere nas mensagens do cliente aqui — elas só precisam estar no
    histórico (`mensagens`) e chegar ao painel em tempo real, o que já é
    feito antes da máquina de estados ser chamada.
    """
    return
