import fakeredis
import pytest
from fastapi.testclient import TestClient
from rq import Queue
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import create_app
from app.config import TestSettings
from app.db import Base, set_session_factory_for_tests
from app.extensions import set_queue_for_tests, set_redis_for_tests
from app.models.setor import SETORES_PADRAO, Setor

HORARIO_COMERCIAL = {
    "seg": ["08:00", "18:00"],
    "ter": ["08:00", "18:00"],
    "qua": ["08:00", "18:00"],
    "qui": ["08:00", "18:00"],
    "sex": ["08:00", "17:00"],
    "sab": None,
    "dom": None,
}


@pytest.fixture()
def app():
    # StaticPool: todas as sessões do teste compartilham a MESMA conexão
    # SQLite em memória (senão cada nova conexão veria um banco vazio).
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    set_session_factory_for_tests(testing_session_factory)

    fake_conn = fakeredis.FakeStrictRedis()
    set_queue_for_tests(Queue("whatsapp", connection=fake_conn, is_async=False))
    set_redis_for_tests(fake_conn)

    fastapi_app = create_app(TestSettings)
    yield fastapi_app

    Base.metadata.drop_all(engine)
    set_session_factory_for_tests(None)


@pytest.fixture()
def client(app):
    return TestClient(app)


@pytest.fixture()
def db_session(app):
    """Sessão aberta diretamente pelo teste, para preparar/inspecionar dados
    sem passar por uma rota HTTP."""
    from app.db import get_session_factory

    session = get_session_factory()()
    yield session
    session.close()


@pytest.fixture()
def setores(db_session):
    criados = {}
    for ordem, dados in enumerate(SETORES_PADRAO):
        setor = Setor(
            codigo=dados["codigo"],
            nome=dados["nome"],
            especial=dados["especial"],
            ordem=ordem,
            horarios=HORARIO_COMERCIAL,
        )
        db_session.add(setor)
        criados[dados["codigo"]] = setor
    db_session.commit()
    return criados
