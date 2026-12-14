from sqlalchemy.orm import Session

from app.bot.states import (
    em_atendimento,
    escolhendo_setor,
    identificando_empresa,
    na_fila,
    respondendo_faq,
)
from app.models.conversa import EstadoConversa
from app.providers.base import EventoWhatsApp, ProvedorWhatsApp

_HANDLERS = {
    EstadoConversa.NOVO: identificando_empresa.tratar,
    EstadoConversa.IDENTIFICANDO_EMPRESA: identificando_empresa.tratar,
    EstadoConversa.ESCOLHENDO_SETOR: escolhendo_setor.tratar,
    EstadoConversa.RESPONDENDO_FAQ: respondendo_faq.tratar,
    EstadoConversa.NA_FILA: na_fila.tratar,
    EstadoConversa.EM_ATENDIMENTO: em_atendimento.tratar,
}


def avancar(
    db: Session, conversa, evento: EventoWhatsApp, provedor: ProvedorWhatsApp, agora=None
) -> None:
    """Avança a conversa um passo a partir do evento recebido.

    Não faz commit — quem chama controla a transação (ver app/jobs/tasks.py).
    """
    estado = EstadoConversa(conversa.estado)
    if estado == EstadoConversa.ENCERRADO:
        raise ValueError(
            "Conversa encerrada não deve ser avançada; crie uma nova conversa para o contato."
        )
    _HANDLERS[estado](db, conversa, evento, provedor, agora)
