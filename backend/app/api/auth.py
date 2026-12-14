from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_atendente_atual
from app.db import get_db
from app.models.atendente import Atendente
from app.security import criar_token, verificar_senha

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    senha: str


class AtendenteOut(BaseModel):
    id: int
    nome: str
    email: str
    setor_id: int
    setor_nome: str
    setor_codigo: str
    is_admin: bool


class LoginResponse(BaseModel):
    token: str
    atendente: AtendenteOut


def _serializar_atendente(atendente: Atendente) -> AtendenteOut:
    return AtendenteOut(
        id=atendente.id,
        nome=atendente.nome,
        email=atendente.email,
        setor_id=atendente.setor_id,
        setor_nome=atendente.setor.nome,
        setor_codigo=atendente.setor.codigo,
        is_admin=atendente.is_admin,
    )


@router.post("/login", response_model=LoginResponse)
def login(dados: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    atendente = db.query(Atendente).filter_by(email=dados.email, ativo=True).first()
    if atendente is None or not verificar_senha(dados.senha, atendente.senha_hash):
        raise HTTPException(status_code=401, detail="email ou senha incorretos")

    # Fica online só depois do login; ver limitação em CLAUDE.md (não há
    # heartbeat/detecção de desconexão nesta fase — logout explícito é o que
    # marca offline).
    atendente.online = True
    db.commit()

    return LoginResponse(token=criar_token(atendente.id), atendente=_serializar_atendente(atendente))


@router.post("/logout")
def logout(
    atendente: Atendente = Depends(get_atendente_atual), db: Session = Depends(get_db)
) -> dict:
    atendente.online = False
    db.commit()
    return {"status": "ok"}


@router.get("/me", response_model=AtendenteOut)
def me(atendente: Atendente = Depends(get_atendente_atual)) -> AtendenteOut:
    return _serializar_atendente(atendente)
