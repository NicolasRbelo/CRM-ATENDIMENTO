from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


_session_factory: sessionmaker | None = None
_test_session_factory: sessionmaker | None = None


def init_engine(database_url: str) -> None:
    global _session_factory
    engine = create_engine(database_url, pool_pre_ping=True)
    _session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def set_session_factory_for_tests(session_factory: sessionmaker | None) -> None:
    """Usado pela fixture de testes para injetar um engine isolado (SQLite em
    memória), sem depender do engine "real" apontado por DATABASE_URL."""
    global _test_session_factory
    _test_session_factory = session_factory


def get_session_factory() -> sessionmaker:
    if _test_session_factory is not None:
        return _test_session_factory
    if _session_factory is None:
        raise RuntimeError("Engine não inicializado. Chame init_engine() antes de usar o banco.")
    return _session_factory


def get_db() -> Generator[Session, None, None]:
    """Dependency do FastAPI: `db: Session = Depends(get_db)`."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
