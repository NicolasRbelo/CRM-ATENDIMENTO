from sqlalchemy.orm import Session

from app.models.atendente import Atendente
from app.models.carteira import Carteira


def rotear(
    db: Session, empresa_id: int | None, setor_id: int
) -> tuple[Atendente | None, Atendente | None]:
    """Decide quem atende uma conversa que acabou de escolher um setor.

    Retorna (atendente_designado, responsavel_carteira):
    - atendente_designado: quem deve ser notificado agora (o responsável da
      carteira, se estiver online; senão o atendente online do setor com
      menos conversas abertas). Pode ser None se ninguém estiver online.
    - responsavel_carteira: o dono da carteira da empresa nesse setor, mesmo
      offline — usado só para sinalizar no painel quem é o responsável.
      None quando não há carteira cadastrada para essa empresa/setor.
    """
    responsavel = None
    if empresa_id is not None:
        carteira = db.query(Carteira).filter_by(empresa_id=empresa_id, setor_id=setor_id).first()
        if carteira:
            responsavel = carteira.atendente

    if responsavel is not None and responsavel.online:
        return responsavel, responsavel

    candidatos = db.query(Atendente).filter_by(setor_id=setor_id, online=True, ativo=True).all()
    candidatos.sort(key=lambda a: a.conversas_abertas(db))
    fallback = candidatos[0] if candidatos else None
    return fallback, responsavel
