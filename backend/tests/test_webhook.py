import pytest

from app.jobs import tasks as tasks_module
from tests.fakes.fake_provider import FakeProvedorWhatsApp


@pytest.fixture()
def fake_provider(monkeypatch):
    fake = FakeProvedorWhatsApp(webhook_secret_token="test-webhook-token")
    monkeypatch.setattr(tasks_module, "_build_provider", lambda settings: fake)
    return fake


def _payload(message_id: str = "evt-1", texto: str = "oi", telefone: str = "5511999999999") -> dict:
    return {
        "event": "messages.upsert",
        "data": {
            "key": {"id": message_id, "remoteJid": f"{telefone}@s.whatsapp.net", "fromMe": False},
            "pushName": "Cliente",
            "message": {"conversation": texto},
            "messageType": "conversation",
        },
    }


def test_token_invalido_retorna_403(client):
    resp = client.post("/webhooks/whatsapp/token-errado", json=_payload())
    assert resp.status_code == 403


def test_mensagem_valida_cria_contato_conversa_e_mensagem(client, setores, fake_provider, db_session):
    from app.models.contato import Contato
    from app.models.conversa import Conversa, EstadoConversa
    from app.models.mensagem import Mensagem

    resp = client.post("/webhooks/whatsapp/test-webhook-token", json=_payload())
    assert resp.status_code == 200

    contato = db_session.query(Contato).filter_by(telefone="5511999999999").first()
    assert contato is not None

    conversa = db_session.query(Conversa).filter_by(contato_id=contato.id).first()
    assert conversa.estado == EstadoConversa.IDENTIFICANDO_EMPRESA.value

    mensagem = db_session.query(Mensagem).filter_by(evolution_message_id="evt-1").first()
    assert mensagem is not None
    assert mensagem.corpo == "oi"
    assert fake_provider.textos_enviados  # bot respondeu pedindo CNPJ


def test_webhook_duplicado_e_idempotente(client, setores, fake_provider, db_session):
    from app.models.mensagem import Mensagem

    payload = _payload(message_id="evt-dup")
    client.post("/webhooks/whatsapp/test-webhook-token", json=payload)
    client.post("/webhooks/whatsapp/test-webhook-token", json=payload)

    assert db_session.query(Mensagem).filter_by(evolution_message_id="evt-dup").count() == 1


def test_conexao_fechada_salva_status_e_dispara_alerta(
    client, setores, fake_provider, db_session, monkeypatch
):
    from app.extensions import obter_status_whatsapp
    from app.models.contato import Contato

    eventos_emitidos = []
    monkeypatch.setattr(
        tasks_module,
        "emit_evento",
        lambda nome, dados, room=None, **kw: eventos_emitidos.append((nome, dados, room)),
    )

    payload = {
        "event": "connection.update",
        "data": {"state": "close", "lastDisconnect": {"error": "Connection Closed"}},
    }
    resp = client.post("/webhooks/whatsapp/test-webhook-token", json=payload)
    assert resp.status_code == 200

    # Não é mensagem: não deve criar contato nem acionar o bot.
    assert db_session.query(Contato).count() == 0
    assert not fake_provider.textos_enviados

    status = obter_status_whatsapp()
    assert status["estado"] == "fechada"
    assert status["motivo"] == "Connection Closed"

    assert eventos_emitidos == [
        ("whatsapp_status", {"estado": "fechada", "motivo": "Connection Closed"}, None)
    ]


def test_conexao_aberta_com_status_reason_200_nao_vira_motivo(
    client, setores, fake_provider, db_session, monkeypatch
):
    # Confirmado contra uma reconexão real: a Evolution API manda
    # statusReason=200 em TODO connection.update, até no "open" saudável —
    # não é um motivo de queda, só o último código HTTP-like da sessão.
    from app.extensions import obter_status_whatsapp

    eventos_emitidos = []
    monkeypatch.setattr(
        tasks_module,
        "emit_evento",
        lambda nome, dados, room=None, **kw: eventos_emitidos.append((nome, dados, room)),
    )

    payload = {
        "event": "connection.update",
        "instance": "botfiscal",
        "data": {
            "instance": "botfiscal",
            "wuid": "5511985203820@s.whatsapp.net",
            "profileName": "Marcela",
            "state": "open",
            "statusReason": 200,
        },
    }
    resp = client.post("/webhooks/whatsapp/test-webhook-token", json=payload)
    assert resp.status_code == 200

    status = obter_status_whatsapp()
    assert status["estado"] == "aberta"
    assert status["motivo"] is None
    assert eventos_emitidos == [("whatsapp_status", {"estado": "aberta", "motivo": None}, None)]


def test_conexao_reaberta_salva_status_e_avisa_painel(
    client, setores, fake_provider, db_session, monkeypatch
):
    from app.extensions import obter_status_whatsapp

    eventos_emitidos = []
    monkeypatch.setattr(
        tasks_module,
        "emit_evento",
        lambda nome, dados, room=None, **kw: eventos_emitidos.append((nome, dados, room)),
    )

    payload = {"event": "connection.update", "data": {"state": "open"}}
    resp = client.post("/webhooks/whatsapp/test-webhook-token", json=payload)
    assert resp.status_code == 200

    assert obter_status_whatsapp()["estado"] == "aberta"
    # Reconectou: o painel precisa saber pra tirar o aviso de tela sozinho.
    assert eventos_emitidos == [("whatsapp_status", {"estado": "aberta", "motivo": None}, None)]


def test_mensagem_de_contato_bloqueado_e_ignorada(client, setores, fake_provider, db_session):
    from app.models.contato import Contato
    from app.models.conversa import Conversa
    from app.models.mensagem import Mensagem

    contato = Contato(telefone="5511999999999", nome="Suspeito", bloqueado=True)
    db_session.add(contato)
    db_session.commit()

    resp = client.post("/webhooks/whatsapp/test-webhook-token", json=_payload())
    assert resp.status_code == 200

    assert db_session.query(Conversa).filter_by(contato_id=contato.id).first() is None
    assert db_session.query(Mensagem).filter_by(evolution_message_id="evt-1").first() is None
    assert not fake_provider.textos_enviados


def test_mensagem_de_grupo_e_ignorada(client, setores, fake_provider, db_session):
    # Confirmado contra um grupo real: o remoteJid de uma mensagem de grupo é
    # o JID do grupo (termina em "@g.us"), não o número de quem mandou. O bot
    # é só para atendimento 1:1 e nunca deve responder dentro de um grupo.
    from app.models.contato import Contato
    from app.models.mensagem import Mensagem

    payload = {
        "event": "messages.upsert",
        "data": {
            "key": {
                "id": "evt-grupo",
                "remoteJid": "120363407442082489@g.us",
                "fromMe": False,
            },
            "pushName": "Alguém do grupo",
            "message": {"conversation": "oi pessoal"},
            "messageType": "conversation",
        },
    }

    resp = client.post("/webhooks/whatsapp/test-webhook-token", json=payload)
    assert resp.status_code == 200

    assert db_session.query(Contato).count() == 0
    assert db_session.query(Mensagem).filter_by(evolution_message_id="evt-grupo").first() is None
    assert not fake_provider.textos_enviados
