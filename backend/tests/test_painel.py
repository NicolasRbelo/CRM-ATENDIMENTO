import pytest

from app.api import painel as painel_module
from app.models.atendente import Atendente
from app.models.contato import Contato
from app.models.conversa import Conversa, EstadoConversa
from app.security import hash_senha
from tests.fakes.fake_provider import FakeProvedorWhatsApp


@pytest.fixture()
def fake_provider(monkeypatch):
    fake = FakeProvedorWhatsApp()
    monkeypatch.setattr(painel_module, "_build_provider", lambda: fake)
    return fake


class _FakeStorage:
    """Substitui o Supabase Storage real nos testes: guarda em memória."""

    def __init__(self) -> None:
        self.salvos: dict[str, tuple[bytes, str]] = {}

    def salvar(self, chave: str, conteudo: bytes, mimetype: str) -> str:
        self.salvos[chave] = (conteudo, mimetype)
        return chave

    def url_assinada(self, chave: str, expira_segundos: int = 3600) -> str:
        return f"https://fake-storage.test/{chave}"


@pytest.fixture()
def fake_storage(monkeypatch):
    fake = _FakeStorage()
    monkeypatch.setattr(painel_module, "_build_storage_client", lambda: fake)
    return fake


def _criar_atendente(db_session, setor, email="ana@escritorio.com", senha="senha-forte-123"):
    atendente = Atendente(
        nome="Ana",
        email=email,
        senha_hash=hash_senha(senha),
        setor_id=setor.id,
        online=False,
    )
    db_session.add(atendente)
    db_session.commit()
    return atendente


def _login(client, email="ana@escritorio.com", senha="senha-forte-123"):
    resp = client.post("/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200
    return resp.json()["token"]


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_login_com_senha_errada_falha(client, setores, db_session):
    _criar_atendente(db_session, setores["fiscal"])
    resp = client.post("/auth/login", json={"email": "ana@escritorio.com", "senha": "errada"})
    assert resp.status_code == 401


def test_login_marca_atendente_online(client, setores, db_session):
    atendente = _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    db_session.refresh(atendente)
    assert atendente.online is True

    resp = client.get("/auth/me", headers=_auth_headers(token))
    assert resp.status_code == 200
    assert resp.json()["setor_codigo"] == "fiscal"


def test_status_whatsapp_desconhecido_por_padrao(client, setores, db_session):
    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    resp = client.get("/painel/status-whatsapp", headers=_auth_headers(token))
    assert resp.status_code == 200
    assert resp.json() == {"estado": "desconhecido", "motivo": None, "atualizado_em": None}


def test_status_whatsapp_reflete_ultimo_evento_de_conexao(client, setores, db_session):
    from app.extensions import salvar_status_whatsapp

    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    salvar_status_whatsapp("fechada", "Connection Closed")

    resp = client.get("/painel/status-whatsapp", headers=_auth_headers(token))
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["estado"] == "fechada"
    assert corpo["motivo"] == "Connection Closed"
    assert corpo["atualizado_em"] is not None


def test_fila_lista_so_do_proprio_setor(client, setores, db_session):
    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    contato_fiscal = Contato(telefone="5511900000001", nome="Cliente Fiscal")
    contato_dp = Contato(telefone="5511900000002", nome="Cliente DP")
    db_session.add_all([contato_fiscal, contato_dp])
    db_session.flush()
    db_session.add_all(
        [
            Conversa(
                contato_id=contato_fiscal.id,
                setor_id=setores["fiscal"].id,
                estado=EstadoConversa.NA_FILA.value,
                contexto={},
            ),
            Conversa(
                contato_id=contato_dp.id,
                setor_id=setores["dp"].id,
                estado=EstadoConversa.NA_FILA.value,
                contexto={},
            ),
        ]
    )
    db_session.commit()

    resp = client.get("/painel/fila", headers=_auth_headers(token))
    assert resp.status_code == 200
    fila = resp.json()
    assert len(fila) == 1
    assert fila[0]["contato_telefone"] == "5511900000001"


def test_assumir_enviar_transferir_encerrar_fluxo_completo(
    client, setores, db_session, fake_provider
):
    atendente_fiscal = _criar_atendente(db_session, setores["fiscal"], "ana@escritorio.com")
    atendente_dp = _criar_atendente(db_session, setores["dp"], "bruno@escritorio.com")
    token_fiscal = _login(client, "ana@escritorio.com")

    contato = Contato(telefone="5511900000009", nome="Cliente Teste")
    db_session.add(contato)
    db_session.flush()
    conversa = Conversa(
        contato_id=contato.id,
        setor_id=setores["fiscal"].id,
        estado=EstadoConversa.NA_FILA.value,
        contexto={},
    )
    db_session.add(conversa)
    db_session.commit()

    resp = client.post(
        f"/painel/conversas/{conversa.id}/assumir", headers=_auth_headers(token_fiscal)
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == EstadoConversa.EM_ATENDIMENTO.value

    resp = client.post(
        f"/painel/conversas/{conversa.id}/mensagens",
        json={"texto": "Olá, como posso ajudar?"},
        headers=_auth_headers(token_fiscal),
    )
    assert resp.status_code == 200
    assert fake_provider.textos_enviados == [("5511900000009", "Olá, como posso ajudar?")]

    resp = client.post(
        f"/painel/conversas/{conversa.id}/transferir",
        json={"atendente_id": atendente_dp.id, "setor_id": setores["dp"].id},
        headers=_auth_headers(token_fiscal),
    )
    assert resp.status_code == 200
    assert resp.json()["setor_id"] == setores["dp"].id

    token_dp = _login(client, "bruno@escritorio.com")
    resp = client.post(
        f"/painel/conversas/{conversa.id}/encerrar", headers=_auth_headers(token_dp)
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == EstadoConversa.ENCERRADO.value


def test_enviar_midia_salva_documento_e_mensagem(
    client, setores, db_session, fake_provider, fake_storage
):
    from app.models.documento import Documento

    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    contato = Contato(telefone="5511900000010", nome="Cliente Mídia")
    db_session.add(contato)
    db_session.flush()
    conversa = Conversa(
        contato_id=contato.id,
        setor_id=setores["fiscal"].id,
        atendente_id=None,
        estado=EstadoConversa.NA_FILA.value,
        contexto={},
    )
    db_session.add(conversa)
    db_session.commit()
    client.post(f"/painel/conversas/{conversa.id}/assumir", headers=_auth_headers(token))

    resp = client.post(
        f"/painel/conversas/{conversa.id}/midia",
        files={"arquivo": ("nota.pdf", b"conteudo-fake-pdf", "application/pdf")},
        data={"legenda": "Segue a nota fiscal"},
        headers=_auth_headers(token),
    )
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["tipo"] == "DOCUMENTO"
    assert corpo["documento_nome"] == "nota.pdf"
    assert corpo["documento_url"] == f"https://fake-storage.test/conversas/{conversa.id}/mensagens/{corpo['id']}/nota.pdf"
    assert fake_provider.midias_enviadas == [
        (contato.telefone, b"conteudo-fake-pdf", "application/pdf")
    ]

    documento = db_session.query(Documento).filter_by(conversa_id=conversa.id).first()
    assert documento is not None
    assert documento.nome_arquivo == "nota.pdf"


def test_bloquear_conversa_bloqueia_contato_e_encerra(client, setores, db_session):
    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    contato = Contato(telefone="5511900000011", nome="Suspeito")
    db_session.add(contato)
    db_session.flush()
    conversa = Conversa(
        contato_id=contato.id,
        setor_id=setores["fiscal"].id,
        estado=EstadoConversa.NA_FILA.value,
        contexto={},
    )
    db_session.add(conversa)
    db_session.commit()

    resp = client.post(f"/painel/conversas/{conversa.id}/bloquear", headers=_auth_headers(token))
    assert resp.status_code == 200
    assert resp.json()["estado"] == EstadoConversa.ENCERRADO.value
    assert resp.json()["contato_bloqueado"] is True

    db_session.refresh(contato)
    assert contato.bloqueado is True


def test_bloquear_e_desbloquear_por_telefone(client, setores, db_session):
    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    resp = client.post(
        "/painel/bloqueios", json={"telefone": "5511900000099"}, headers=_auth_headers(token)
    )
    assert resp.status_code == 200
    contato_id = resp.json()["id"]

    resp = client.get("/painel/bloqueios", headers=_auth_headers(token))
    assert resp.status_code == 200
    assert any(c["telefone"] == "5511900000099" for c in resp.json())

    resp = client.post(
        f"/painel/bloqueios/{contato_id}/desbloquear", headers=_auth_headers(token)
    )
    assert resp.status_code == 200

    resp = client.get("/painel/bloqueios", headers=_auth_headers(token))
    assert resp.json() == []


def test_qrcode_whatsapp_requer_admin(client, setores, db_session, fake_provider):
    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    resp = client.get("/painel/whatsapp/qrcode", headers=_auth_headers(token))
    assert resp.status_code == 403


def test_qrcode_whatsapp_admin_recebe_base64(client, setores, db_session, fake_provider):
    atendente = _criar_atendente(db_session, setores["fiscal"])
    atendente.is_admin = True
    db_session.commit()
    token = _login(client)

    resp = client.get("/painel/whatsapp/qrcode", headers=_auth_headers(token))
    assert resp.status_code == 200
    assert resp.json()["qrcode_base64"] == fake_provider.qrcode_para_retornar


def test_faqs_crud(client, setores, db_session):
    _criar_atendente(db_session, setores["fiscal"])
    token = _login(client)

    resp = client.post(
        "/painel/faqs",
        json={"pergunta": "Qual o horário?", "resposta": "8h às 18h."},
        headers=_auth_headers(token),
    )
    assert resp.status_code == 200
    faq_id = resp.json()["id"]
    assert resp.json()["ativo"] is True

    resp = client.get("/painel/faqs", headers=_auth_headers(token))
    assert len(resp.json()) == 1

    resp = client.put(
        f"/painel/faqs/{faq_id}", json={"ativo": False}, headers=_auth_headers(token)
    )
    assert resp.status_code == 200
    assert resp.json()["ativo"] is False

    resp = client.delete(f"/painel/faqs/{faq_id}", headers=_auth_headers(token))
    assert resp.status_code == 200

    resp = client.get("/painel/faqs", headers=_auth_headers(token))
    assert resp.json() == []
