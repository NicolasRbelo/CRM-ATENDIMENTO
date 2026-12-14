from datetime import datetime, timezone

from app.bot.state_machine import avancar
from app.models.contato import Contato, ContatoEmpresa
from app.models.conversa import Conversa, EstadoConversa
from app.models.empresa import EmpresaCliente
from app.providers.base import EventoWhatsApp
from tests.fakes.fake_provider import FakeProvedorWhatsApp


def _evento(telefone: str, texto: str | None, message_id: str = "msg-1") -> EventoWhatsApp:
    return EventoWhatsApp(
        message_id=message_id,
        telefone=telefone,
        tipo="texto",
        texto=texto,
        midia_referencia=None,
        nome_contato="Cliente Teste",
        recebido_em=datetime.now(timezone.utc),
    )


def _nova_conversa(db_session, telefone: str = "5511988887777") -> Conversa:
    contato = Contato(telefone=telefone, nome="Cliente Teste")
    db_session.add(contato)
    db_session.flush()
    conversa = Conversa(contato_id=contato.id, estado=EstadoConversa.NOVO.value, contexto={})
    db_session.add(conversa)
    db_session.flush()
    return conversa


def test_bot_registra_proprias_mensagens_no_historico(db_session, setores):
    # Achado testando com um número real: o atendente que assume a conversa
    # depois precisa ver o que o bot já perguntou, não só a fala do cliente.
    from app.models.mensagem import Mensagem, Remetente

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)

    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)
    db_session.flush()

    mensagens_bot = (
        db_session.query(Mensagem)
        .filter_by(conversa_id=conversa.id, remetente=Remetente.BOT.value)
        .all()
    )
    assert len(mensagens_bot) == 1
    assert "CNPJ" in mensagens_bot[0].corpo
    assert mensagens_bot[0].evolution_message_id is not None


def test_cliente_sem_empresa_e_perguntado_sobre_cnpj(db_session, setores):
    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)

    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)

    assert conversa.estado == EstadoConversa.IDENTIFICANDO_EMPRESA.value
    assert "CNPJ" in provedor.textos_enviados[-1][1]


def test_cnpj_valido_leva_ao_menu_de_setores(db_session, setores):
    empresa = EmpresaCliente(cnpj="12345678000190", razao_social="ACME")
    db_session.add(empresa)
    db_session.commit()

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)  # pergunta CNPJ

    avancar(
        db_session, conversa, _evento(conversa.contato.telefone, "12.345.678/0001-90"), provedor
    )

    assert conversa.estado == EstadoConversa.ESCOLHENDO_SETOR.value
    assert conversa.empresa_id == empresa.id
    assert "Fiscal" in provedor.textos_enviados[-1][1]


def test_cnpj_invalido_tres_vezes_cai_em_quero_ser_cliente(db_session, setores):
    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)

    for _ in range(2):
        avancar(
            db_session, conversa, _evento(conversa.contato.telefone, "00000000000000"), provedor
        )
        assert conversa.estado == EstadoConversa.IDENTIFICANDO_EMPRESA.value

    avancar(db_session, conversa, _evento(conversa.contato.telefone, "00000000000000"), provedor)

    assert conversa.estado == EstadoConversa.NA_FILA.value
    assert conversa.setor_id == setores["quero_ser_cliente"].id


def test_escolher_setor_por_numero_avanca_para_fila(db_session, setores):
    empresa = EmpresaCliente(cnpj="99999999000199", razao_social="Empresa X")
    db_session.add(empresa)
    db_session.commit()

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    conversa.empresa_id = empresa.id
    conversa.estado = EstadoConversa.ESCOLHENDO_SETOR.value
    db_session.commit()

    avancar(db_session, conversa, _evento(conversa.contato.telefone, "1"), provedor)  # 1 = Fiscal

    assert conversa.estado == EstadoConversa.NA_FILA.value
    assert conversa.setor_id == setores["fiscal"].id


def test_escolher_setor_invalido_repete_menu(db_session, setores):
    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    conversa.estado = EstadoConversa.ESCOLHENDO_SETOR.value
    db_session.commit()

    avancar(db_session, conversa, _evento(conversa.contato.telefone, "99"), provedor)

    assert conversa.estado == EstadoConversa.ESCOLHENDO_SETOR.value
    assert "Não entendi" in provedor.textos_enviados[-1][1]


def test_multiplas_empresas_vinculadas_pergunta_qual(db_session, setores):
    empresa_a = EmpresaCliente(cnpj="11111111000111", razao_social="Empresa A")
    empresa_b = EmpresaCliente(cnpj="22222222000122", razao_social="Empresa B")
    db_session.add_all([empresa_a, empresa_b])
    db_session.flush()

    conversa = _nova_conversa(db_session)
    db_session.add_all(
        [
            ContatoEmpresa(contato_id=conversa.contato_id, empresa_id=empresa_a.id),
            ContatoEmpresa(contato_id=conversa.contato_id, empresa_id=empresa_b.id),
        ]
    )
    db_session.commit()

    provedor = FakeProvedorWhatsApp()
    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)
    assert conversa.estado == EstadoConversa.IDENTIFICANDO_EMPRESA.value
    assert "Empresa A" in provedor.textos_enviados[-1][1]

    avancar(db_session, conversa, _evento(conversa.contato.telefone, "2"), provedor)
    assert conversa.empresa_id == empresa_b.id
    assert conversa.estado == EstadoConversa.ESCOLHENDO_SETOR.value


def test_deixar_de_ser_cliente_vai_para_fila_do_setor(db_session, setores):
    empresa = EmpresaCliente(cnpj="33333333000133", razao_social="Empresa Y")
    db_session.add(empresa)
    db_session.flush()

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    conversa.empresa_id = empresa.id
    conversa.estado = EstadoConversa.ESCOLHENDO_SETOR.value
    db_session.commit()

    opcao = str(setores["deixar_de_ser_cliente"].ordem + 1)
    avancar(db_session, conversa, _evento(conversa.contato.telefone, opcao), provedor)

    assert conversa.estado == EstadoConversa.NA_FILA.value
    assert conversa.setor_id == setores["deixar_de_ser_cliente"].id


def test_menu_de_setor_lista_faq_quando_existe_pergunta_ativa(db_session, setores):
    from app.models.faq import Faq

    db_session.add(Faq(pergunta="Qual o horário de atendimento?", resposta="8h às 18h.", ordem=0))
    empresa = EmpresaCliente(cnpj="44444444000144", razao_social="Empresa Z")
    db_session.add(empresa)
    db_session.commit()

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)
    avancar(
        db_session, conversa, _evento(conversa.contato.telefone, "44.444.444/0001-44"), provedor
    )

    assert conversa.estado == EstadoConversa.ESCOLHENDO_SETOR.value
    assert "Perguntas frequentes" in provedor.textos_enviados[-1][1]


def test_faq_inativa_nao_aparece_no_menu(db_session, setores):
    from app.models.faq import Faq

    db_session.add(
        Faq(pergunta="Pergunta desativada", resposta="resposta", ativo=False, ordem=0)
    )
    empresa = EmpresaCliente(cnpj="66666666000166", razao_social="Empresa Inativa")
    db_session.add(empresa)
    db_session.commit()

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    avancar(db_session, conversa, _evento(conversa.contato.telefone, None), provedor)
    avancar(
        db_session, conversa, _evento(conversa.contato.telefone, "66.666.666/0001-66"), provedor
    )

    assert "Perguntas frequentes" not in provedor.textos_enviados[-1][1]


def test_escolher_faq_responde_e_volta_ao_menu_com_zero(db_session, setores):
    from app.models.faq import Faq

    faq = Faq(pergunta="Qual o horário de atendimento?", resposta="8h às 18h.", ordem=0)
    db_session.add(faq)
    empresa = EmpresaCliente(cnpj="55555555000155", razao_social="Empresa W")
    db_session.add(empresa)
    db_session.commit()

    provedor = FakeProvedorWhatsApp()
    conversa = _nova_conversa(db_session)
    conversa.empresa_id = empresa.id
    conversa.estado = EstadoConversa.ESCOLHENDO_SETOR.value
    db_session.commit()

    opcao_faq = str(len(setores) + 1)
    avancar(db_session, conversa, _evento(conversa.contato.telefone, opcao_faq), provedor)
    assert conversa.estado == EstadoConversa.RESPONDENDO_FAQ.value
    assert "Qual o horário" in provedor.textos_enviados[-1][1]

    avancar(db_session, conversa, _evento(conversa.contato.telefone, "1"), provedor)
    assert provedor.textos_enviados[-2][1] == faq.resposta
    assert "Mais alguma dúvida" in provedor.textos_enviados[-1][1]
    assert conversa.estado == EstadoConversa.RESPONDENDO_FAQ.value

    avancar(db_session, conversa, _evento(conversa.contato.telefone, "0"), provedor)
    assert conversa.estado == EstadoConversa.ESCOLHENDO_SETOR.value
