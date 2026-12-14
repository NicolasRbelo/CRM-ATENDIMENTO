from sqlalchemy.orm import Session

from app.providers.base import EventoWhatsApp, ProvedorWhatsApp


def tratar(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp, agora=None
) -> None:
    """Conversa já está na fila do setor. A mensagem em si já foi persistida
    (e emitida ao painel por socket) antes da máquina de estados ser chamada —
    aqui não há bot a mais a fazer além de deixar a mensagem no histórico.
    """
    return
