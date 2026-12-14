from datetime import datetime
from zoneinfo import ZoneInfo

import holidays

_DIAS = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
_FERIADOS_BR = holidays.country_holidays("BR")


def dentro_do_horario(
    horarios: dict, agora: datetime | None = None, tz_nome: str = "America/Sao_Paulo"
) -> bool:
    """`horarios` no formato {"seg": ["08:00", "18:00"], ..., "sab": None, "dom": None}."""
    tz = ZoneInfo(tz_nome)
    agora = (agora or datetime.now(tz)).astimezone(tz)

    if agora.date() in _FERIADOS_BR:
        return False

    janela = horarios.get(_DIAS[agora.weekday()])
    if not janela:
        return False

    inicio_h, inicio_m = (int(p) for p in janela[0].split(":"))
    fim_h, fim_m = (int(p) for p in janela[1].split(":"))
    inicio = agora.replace(hour=inicio_h, minute=inicio_m, second=0, microsecond=0)
    fim = agora.replace(hour=fim_h, minute=fim_m, second=0, microsecond=0)
    return inicio <= agora <= fim
