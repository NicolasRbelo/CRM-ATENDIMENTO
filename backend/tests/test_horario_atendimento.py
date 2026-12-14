from datetime import datetime
from zoneinfo import ZoneInfo

from app.bot.horario_atendimento import dentro_do_horario

HORARIO = {
    "seg": ["08:00", "18:00"],
    "ter": ["08:00", "18:00"],
    "qua": ["08:00", "18:00"],
    "qui": ["08:00", "18:00"],
    "sex": ["08:00", "17:00"],
    "sab": None,
    "dom": None,
}

TZ = ZoneInfo("America/Sao_Paulo")


def test_dentro_do_horario_em_dia_util():
    segunda_10h = datetime(2026, 11, 30, 10, 0, tzinfo=TZ)  # segunda-feira
    assert dentro_do_horario(HORARIO, agora=segunda_10h) is True


def test_fora_do_horario_de_noite():
    segunda_20h = datetime(2026, 11, 30, 20, 0, tzinfo=TZ)
    assert dentro_do_horario(HORARIO, agora=segunda_20h) is False


def test_fora_do_horario_no_fim_de_semana():
    sabado_10h = datetime(2026, 12, 5, 10, 0, tzinfo=TZ)
    assert dentro_do_horario(HORARIO, agora=sabado_10h) is False


def test_feriado_nacional_fica_fora_do_horario():
    natal_10h = datetime(2026, 12, 25, 10, 0, tzinfo=TZ)  # feriado nacional
    assert dentro_do_horario(HORARIO, agora=natal_10h) is False


def test_sexta_respeita_horario_reduzido():
    sexta_17h30 = datetime(2026, 12, 4, 17, 30, tzinfo=TZ)
    assert dentro_do_horario(HORARIO, agora=sexta_17h30) is False
