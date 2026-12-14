import logging
from datetime import datetime, timezone

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_atendente_admin, get_atendente_atual
from app.config import Settings
from app.db import get_db
from app.extensions import obter_status_whatsapp
from app.models.atendente import Atendente
from app.models.contato import Contato
from app.models.conversa import Conversa, EstadoConversa
from app.models.documento import Documento
from app.models.faq import Faq
from app.models.mensagem import Mensagem, Remetente
from app.models.setor import Setor
from app.providers.base import ProvedorError
from app.providers.evolution_api import EvolutionApiProvider
from app.storage.supabase_storage import SupabaseStorage, build_storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/painel", tags=["painel"])

_TIPOS_POR_PREFIXO_MIME = {"image": "IMAGEM", "audio": "AUDIO", "video": "VIDEO"}
_TAMANHO_MAXIMO_MIDIA = 16 * 1024 * 1024  # 16 MiB — mesmo limite prático do WhatsApp


def _tipo_por_mimetype(mimetype: str) -> str:
    prefixo = mimetype.split("/")[0] if "/" in mimetype else ""
    return _TIPOS_POR_PREFIXO_MIME.get(prefixo, "DOCUMENTO")


def _build_provider() -> EvolutionApiProvider:
    return EvolutionApiProvider(
        base_url=Settings.EVOLUTION_BASE_URL,
        api_key=Settings.EVOLUTION_API_KEY,
        instance_name=Settings.EVOLUTION_INSTANCE_NAME,
        webhook_secret_token=Settings.WEBHOOK_SECRET_TOKEN,
    )


def _build_storage_client() -> SupabaseStorage:
    return build_storage(Settings)


async def _notificar(request: Request, conversa: Conversa) -> None:
    if not conversa.setor_id:
        return
    await request.app.state.sio.emit(
        "conversa_atualizada",
        {"conversa_id": conversa.id, "estado": conversa.estado},
        room=f"setor-{conversa.setor_id}",
        namespace="/painel",
    )


class SetorOut(BaseModel):
    id: int
    codigo: str
    nome: str


class StatusWhatsAppOut(BaseModel):
    estado: str
    motivo: str | None
    atualizado_em: str | None


class QrCodeOut(BaseModel):
    qrcode_base64: str | None


class FaqOut(BaseModel):
    id: int
    pergunta: str
    resposta: str
    ativo: bool
    ordem: int


class FaqIn(BaseModel):
    pergunta: str
    resposta: str
    ativo: bool = True
    ordem: int = 0


class FaqUpdate(BaseModel):
    pergunta: str | None = None
    resposta: str | None = None
    ativo: bool | None = None
    ordem: int | None = None


class ConversaResumo(BaseModel):
    id: int
    contato_nome: str | None
    contato_telefone: str
    contato_bloqueado: bool
    empresa_nome: str | None
    setor_id: int | None
    setor_nome: str | None
    setor_codigo: str | None
    estado: str
    atendente_id: int | None
    responsavel_sinalizado_id: int | None
    criado_em: str
    ultima_mensagem: str | None


class MensagemOut(BaseModel):
    id: int
    remetente: str
    tipo: str
    corpo: str | None
    criado_em: str
    documento_url: str | None = None
    documento_nome: str | None = None


class ContatoBloqueadoOut(BaseModel):
    id: int
    telefone: str
    nome: str | None


class BloquearTelefoneRequest(BaseModel):
    telefone: str


class EnviarMensagemRequest(BaseModel):
    texto: str


class TransferirRequest(BaseModel):
    setor_id: int | None = None
    atendente_id: int | None = None


def _serializar_conversa(conversa: Conversa) -> ConversaResumo:
    ultima = conversa.mensagens[-1] if conversa.mensagens else None
    return ConversaResumo(
        id=conversa.id,
        contato_nome=conversa.contato.nome,
        contato_telefone=conversa.contato.telefone,
        contato_bloqueado=conversa.contato.bloqueado,
        empresa_nome=conversa.empresa.razao_social if conversa.empresa else None,
        setor_id=conversa.setor_id,
        setor_nome=conversa.setor.nome if conversa.setor else None,
        setor_codigo=conversa.setor.codigo if conversa.setor else None,
        estado=conversa.estado,
        atendente_id=conversa.atendente_id,
        responsavel_sinalizado_id=conversa.responsavel_sinalizado_id,
        criado_em=conversa.criado_em.isoformat(),
        ultima_mensagem=ultima.corpo if ultima else None,
    )


def _serializar_mensagem(m: Mensagem, storage: SupabaseStorage) -> MensagemOut:
    documento_url = None
    if m.documento is not None:
        try:
            documento_url = storage.url_assinada(m.documento.storage_key)
        except (BotoCoreError, ClientError):
            # Supabase Storage fora do ar: degrada pra mensagem sem anexo em
            # vez de quebrar a listagem inteira da conversa.
            logger.exception("Falha ao gerar URL assinada (mensagem_id=%s).", m.id)
    return MensagemOut(
        id=m.id,
        remetente=m.remetente,
        tipo=m.tipo,
        corpo=m.corpo,
        criado_em=m.criado_em.isoformat(),
        documento_url=documento_url,
        documento_nome=m.documento.nome_arquivo if m.documento else None,
    )


def _buscar_conversa_acessivel(db: Session, conversa_id: int, atendente: Atendente) -> Conversa:
    conversa = db.query(Conversa).filter_by(id=conversa_id).first()
    if conversa is None:
        raise HTTPException(status_code=404, detail="conversa não encontrada")
    if conversa.setor_id != atendente.setor_id and conversa.atendente_id != atendente.id:
        raise HTTPException(status_code=403, detail="conversa de outro setor")
    return conversa


@router.get("/setores", response_model=list[SetorOut])
def listar_setores(db: Session = Depends(get_db)) -> list[SetorOut]:
    setores = db.query(Setor).filter_by(ativo=True).order_by(Setor.ordem).all()
    return [SetorOut(id=s.id, codigo=s.codigo, nome=s.nome) for s in setores]


@router.get("/status-whatsapp", response_model=StatusWhatsAppOut)
def status_whatsapp(
    atendente: Atendente = Depends(get_atendente_atual),
) -> StatusWhatsAppOut:
    status = obter_status_whatsapp()
    if status is None:
        # Nenhum evento de conexão chegou ainda nesse deploy do Redis — não
        # dá pra saber se está tudo bem ou se nunca conectou.
        return StatusWhatsAppOut(estado="desconhecido", motivo=None, atualizado_em=None)
    return StatusWhatsAppOut(**status)


@router.get("/whatsapp/qrcode", response_model=QrCodeOut)
def obter_qrcode_whatsapp(
    atendente: Atendente = Depends(get_atendente_admin),
) -> QrCodeOut:
    """Reconexão de emergência: cria/reconecta a instância da Evolution API e
    devolve o QR code pra escanear com um número novo, sem precisar de
    `docker exec` (ver scripts/parear_whatsapp.py, mantido como fallback de
    bootstrap). Só admin — qualquer atendente logado consegue ver o status
    em `/painel/status-whatsapp`, mas disparar uma reconexão pode derrubar a
    sessão que já está funcionando se feito por engano."""
    provedor = _build_provider()
    webhook_url = f"http://backend:5000/webhooks/whatsapp/{Settings.WEBHOOK_SECRET_TOKEN}"
    try:
        qrcode_base64 = provedor.obter_qrcode_pareamento(webhook_url)
    except ProvedorError:
        logger.exception("Falha ao obter QR code de pareamento do WhatsApp.")
        raise HTTPException(
            status_code=502, detail="Não foi possível falar com a Evolution API."
        ) from None
    return QrCodeOut(qrcode_base64=qrcode_base64)


def _serializar_faq(faq: Faq) -> FaqOut:
    return FaqOut(id=faq.id, pergunta=faq.pergunta, resposta=faq.resposta, ativo=faq.ativo, ordem=faq.ordem)


@router.get("/faqs", response_model=list[FaqOut])
def listar_faqs(
    atendente: Atendente = Depends(get_atendente_atual), db: Session = Depends(get_db)
) -> list[FaqOut]:
    faqs = db.query(Faq).order_by(Faq.ordem).all()
    return [_serializar_faq(f) for f in faqs]


@router.post("/faqs", response_model=FaqOut)
def criar_faq(
    dados: FaqIn,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> FaqOut:
    faq = Faq(pergunta=dados.pergunta, resposta=dados.resposta, ativo=dados.ativo, ordem=dados.ordem)
    db.add(faq)
    db.commit()
    return _serializar_faq(faq)


@router.put("/faqs/{faq_id}", response_model=FaqOut)
def atualizar_faq(
    faq_id: int,
    dados: FaqUpdate,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> FaqOut:
    faq = db.query(Faq).filter_by(id=faq_id).first()
    if faq is None:
        raise HTTPException(status_code=404, detail="pergunta não encontrada")
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(faq, campo, valor)
    db.commit()
    return _serializar_faq(faq)


@router.delete("/faqs/{faq_id}")
def remover_faq(
    faq_id: int,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> dict:
    faq = db.query(Faq).filter_by(id=faq_id).first()
    if faq is None:
        raise HTTPException(status_code=404, detail="pergunta não encontrada")
    db.delete(faq)
    db.commit()
    return {"status": "ok"}


@router.get("/fila", response_model=list[ConversaResumo])
def listar_fila(
    atendente: Atendente = Depends(get_atendente_atual), db: Session = Depends(get_db)
) -> list[ConversaResumo]:
    conversas = (
        db.query(Conversa)
        .filter(
            Conversa.setor_id == atendente.setor_id,
            Conversa.estado == EstadoConversa.NA_FILA.value,
        )
        .order_by(Conversa.criado_em)
        .all()
    )
    return [_serializar_conversa(c) for c in conversas]


@router.get("/minhas-conversas", response_model=list[ConversaResumo])
def listar_minhas_conversas(
    atendente: Atendente = Depends(get_atendente_atual), db: Session = Depends(get_db)
) -> list[ConversaResumo]:
    conversas = (
        db.query(Conversa)
        .filter(
            Conversa.atendente_id == atendente.id,
            Conversa.estado == EstadoConversa.EM_ATENDIMENTO.value,
        )
        .order_by(Conversa.criado_em)
        .all()
    )
    return [_serializar_conversa(c) for c in conversas]


@router.get("/conversas/{conversa_id}", response_model=ConversaResumo)
def obter_conversa(
    conversa_id: int,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ConversaResumo:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    return _serializar_conversa(conversa)


@router.get("/conversas/{conversa_id}/mensagens", response_model=list[MensagemOut])
def listar_mensagens(
    conversa_id: int,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> list[MensagemOut]:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    storage = _build_storage_client()
    return [_serializar_mensagem(m, storage) for m in conversa.mensagens]


@router.post("/conversas/{conversa_id}/midia", response_model=MensagemOut)
async def enviar_midia(
    conversa_id: int,
    request: Request,
    arquivo: UploadFile = File(...),
    legenda: str | None = Form(None),
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> MensagemOut:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    if conversa.estado != EstadoConversa.EM_ATENDIMENTO.value or conversa.atendente_id != atendente.id:
        raise HTTPException(status_code=409, detail="você não está atendendo esta conversa")

    conteudo = await arquivo.read()
    if len(conteudo) > _TAMANHO_MAXIMO_MIDIA:
        raise HTTPException(status_code=413, detail="arquivo maior que 16 MB")

    mimetype = arquivo.content_type or "application/octet-stream"
    provedor = _build_provider()
    try:
        message_id = provedor.enviar_midia(conversa.contato.telefone, conteudo, mimetype, legenda)
    except ProvedorError:
        logger.exception("Falha ao enviar mídia via Evolution API (conversa_id=%s).", conversa.id)
        raise HTTPException(
            status_code=502, detail="Não foi possível enviar pelo WhatsApp. Tente de novo."
        ) from None

    mensagem = Mensagem(
        conversa_id=conversa.id,
        atendente_id=atendente.id,
        evolution_message_id=message_id,
        remetente=Remetente.ATENDENTE.value,
        tipo=_tipo_por_mimetype(mimetype),
        corpo=legenda,
    )
    db.add(mensagem)
    db.flush()

    storage = _build_storage_client()
    chave = f"conversas/{conversa.id}/mensagens/{mensagem.id}/{arquivo.filename}"
    try:
        storage.salvar(chave, conteudo, mimetype)
    except (BotoCoreError, ClientError):
        logger.exception("Falha ao salvar mídia no Storage (conversa_id=%s).", conversa.id)
        raise HTTPException(
            status_code=502, detail="Mensagem enviada, mas falhou ao guardar o anexo."
        ) from None

    db.add(
        Documento(
            conversa=conversa,
            mensagem=mensagem,
            empresa_id=conversa.empresa_id,
            tipo=_tipo_por_mimetype(mimetype),
            nome_arquivo=arquivo.filename,
            storage_key=chave,
        )
    )
    db.commit()
    await _notificar(request, conversa)
    return _serializar_mensagem(mensagem, storage)


@router.post("/conversas/{conversa_id}/bloquear", response_model=ConversaResumo)
async def bloquear_conversa(
    conversa_id: int,
    request: Request,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ConversaResumo:
    """Bloqueia o contato (suspeito/não-cliente) e encerra a conversa. O bot
    passa a ignorar silenciosamente qualquer mensagem futura desse número —
    ver app/jobs/tasks.py::_buscar_ou_criar_contato."""
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    conversa.contato.bloqueado = True
    conversa.estado = EstadoConversa.ENCERRADO.value
    conversa.encerrado_em = datetime.now(timezone.utc)
    db.commit()
    await _notificar(request, conversa)
    return _serializar_conversa(conversa)


@router.get("/bloqueios", response_model=list[ContatoBloqueadoOut])
def listar_bloqueios(
    atendente: Atendente = Depends(get_atendente_atual), db: Session = Depends(get_db)
) -> list[ContatoBloqueadoOut]:
    contatos = db.query(Contato).filter_by(bloqueado=True).order_by(Contato.id.desc()).all()
    return [ContatoBloqueadoOut(id=c.id, telefone=c.telefone, nome=c.nome) for c in contatos]


@router.post("/bloqueios", response_model=ContatoBloqueadoOut)
def bloquear_telefone(
    dados: BloquearTelefoneRequest,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ContatoBloqueadoOut:
    """Bloqueio proativo por número — para quando o suspeito ainda nem
    escreveu (ex: denúncia externa), sem precisar de uma conversa existente."""
    contato = db.query(Contato).filter_by(telefone=dados.telefone).first()
    if contato is None:
        contato = Contato(telefone=dados.telefone, bloqueado=True)
        db.add(contato)
    else:
        contato.bloqueado = True
    db.commit()
    return ContatoBloqueadoOut(id=contato.id, telefone=contato.telefone, nome=contato.nome)


@router.post("/bloqueios/{contato_id}/desbloquear", response_model=ContatoBloqueadoOut)
def desbloquear_contato(
    contato_id: int,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ContatoBloqueadoOut:
    contato = db.query(Contato).filter_by(id=contato_id).first()
    if contato is None:
        raise HTTPException(status_code=404, detail="contato não encontrado")
    contato.bloqueado = False
    db.commit()
    return ContatoBloqueadoOut(id=contato.id, telefone=contato.telefone, nome=contato.nome)


@router.post("/conversas/{conversa_id}/assumir", response_model=ConversaResumo)
async def assumir_conversa(
    conversa_id: int,
    request: Request,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ConversaResumo:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    if conversa.estado != EstadoConversa.NA_FILA.value:
        raise HTTPException(status_code=409, detail="conversa não está na fila")

    conversa.estado = EstadoConversa.EM_ATENDIMENTO.value
    conversa.atendente_id = atendente.id
    conversa.responsavel_sinalizado_id = None
    db.commit()
    await _notificar(request, conversa)
    return _serializar_conversa(conversa)


@router.post("/conversas/{conversa_id}/mensagens", response_model=MensagemOut)
async def enviar_mensagem(
    conversa_id: int,
    dados: EnviarMensagemRequest,
    request: Request,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> MensagemOut:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    if conversa.estado != EstadoConversa.EM_ATENDIMENTO.value or conversa.atendente_id != atendente.id:
        raise HTTPException(status_code=409, detail="você não está atendendo esta conversa")

    provedor = _build_provider()
    try:
        message_id = provedor.enviar_texto(conversa.contato.telefone, dados.texto)
    except ProvedorError:
        logger.exception("Falha ao enviar mensagem via Evolution API (conversa_id=%s).", conversa.id)
        raise HTTPException(
            status_code=502, detail="Não foi possível enviar pelo WhatsApp. Tente de novo."
        ) from None

    mensagem = Mensagem(
        conversa_id=conversa.id,
        atendente_id=atendente.id,
        evolution_message_id=message_id,
        remetente=Remetente.ATENDENTE.value,
        tipo="TEXTO",
        corpo=dados.texto,
    )
    db.add(mensagem)
    db.commit()
    await _notificar(request, conversa)
    return _serializar_mensagem(mensagem, _build_storage_client())


@router.post("/conversas/{conversa_id}/transferir", response_model=ConversaResumo)
async def transferir_conversa(
    conversa_id: int,
    dados: TransferirRequest,
    request: Request,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ConversaResumo:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)

    if dados.atendente_id is not None:
        setor_destino = dados.setor_id or conversa.setor_id
        novo_atendente = db.query(Atendente).filter_by(id=dados.atendente_id, setor_id=setor_destino).first()
        if novo_atendente is None:
            raise HTTPException(status_code=400, detail="atendente inválido para esse setor")
        conversa.setor_id = setor_destino
        conversa.atendente_id = novo_atendente.id
        conversa.estado = EstadoConversa.EM_ATENDIMENTO.value
    elif dados.setor_id is not None:
        setor = db.query(Setor).filter_by(id=dados.setor_id, ativo=True).first()
        if setor is None:
            raise HTTPException(status_code=400, detail="setor inválido")
        conversa.setor_id = setor.id
        conversa.atendente_id = None
        conversa.responsavel_sinalizado_id = None
        conversa.estado = EstadoConversa.NA_FILA.value
    else:
        raise HTTPException(status_code=400, detail="informe setor_id ou atendente_id")

    db.commit()
    await _notificar(request, conversa)
    return _serializar_conversa(conversa)


@router.post("/conversas/{conversa_id}/encerrar", response_model=ConversaResumo)
async def encerrar_conversa(
    conversa_id: int,
    request: Request,
    atendente: Atendente = Depends(get_atendente_atual),
    db: Session = Depends(get_db),
) -> ConversaResumo:
    conversa = _buscar_conversa_acessivel(db, conversa_id, atendente)
    conversa.estado = EstadoConversa.ENCERRADO.value
    conversa.encerrado_em = datetime.now(timezone.utc)
    db.commit()
    await _notificar(request, conversa)
    return _serializar_conversa(conversa)
