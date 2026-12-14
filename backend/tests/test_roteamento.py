from app.models.atendente import Atendente
from app.models.carteira import Carteira
from app.models.conversa import Conversa, EstadoConversa
from app.models.empresa import EmpresaCliente
from app.routing.carteira import rotear


def _criar_empresa(db_session) -> EmpresaCliente:
    empresa = EmpresaCliente(cnpj="11222333000144", razao_social="Empresa Teste")
    db_session.add(empresa)
    db_session.flush()
    return empresa


def _criar_atendente(db_session, setor, online: bool, email: str) -> Atendente:
    atendente = Atendente(
        nome=email, email=email, senha_hash="x", setor_id=setor.id, online=online
    )
    db_session.add(atendente)
    db_session.flush()
    return atendente


def test_responsavel_online_e_designado_diretamente(db_session, setores):
    setor = setores["fiscal"]
    empresa = _criar_empresa(db_session)
    responsavel = _criar_atendente(db_session, setor, online=True, email="resp@x.com")
    db_session.add(
        Carteira(empresa_id=empresa.id, setor_id=setor.id, atendente_id=responsavel.id)
    )
    db_session.commit()

    designado, sinalizado = rotear(db_session, empresa.id, setor.id)

    assert designado.id == responsavel.id
    assert sinalizado.id == responsavel.id


def test_responsavel_offline_cai_no_fallback_e_sinaliza_responsavel(db_session, setores):
    setor = setores["fiscal"]
    empresa = _criar_empresa(db_session)
    responsavel = _criar_atendente(db_session, setor, online=False, email="resp@x.com")
    fallback = _criar_atendente(db_session, setor, online=True, email="fallback@x.com")
    db_session.add(
        Carteira(empresa_id=empresa.id, setor_id=setor.id, atendente_id=responsavel.id)
    )
    db_session.commit()

    designado, sinalizado = rotear(db_session, empresa.id, setor.id)

    assert designado.id == fallback.id
    assert sinalizado.id == responsavel.id


def test_fallback_escolhe_quem_tem_menos_conversas_abertas(db_session, setores):
    setor = setores["fiscal"]
    ocupado = _criar_atendente(db_session, setor, online=True, email="ocupado@x.com")
    livre = _criar_atendente(db_session, setor, online=True, email="livre@x.com")
    db_session.commit()

    from app.models.contato import Contato

    contato = Contato(telefone="5511999999999", nome="Cliente")
    db_session.add(contato)
    db_session.flush()
    for _ in range(3):
        db_session.add(
            Conversa(
                contato_id=contato.id,
                setor_id=setor.id,
                atendente_id=ocupado.id,
                estado=EstadoConversa.EM_ATENDIMENTO.value,
                contexto={},
            )
        )
    db_session.commit()

    designado, sinalizado = rotear(db_session, None, setor.id)

    assert designado.id == livre.id
    assert sinalizado is None


def test_sem_ninguem_online_retorna_none(db_session, setores):
    setor = setores["fiscal"]
    _criar_atendente(db_session, setor, online=False, email="offline@x.com")
    db_session.commit()

    designado, sinalizado = rotear(db_session, None, setor.id)

    assert designado is None
    assert sinalizado is None
