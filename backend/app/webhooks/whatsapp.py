import logging

from fastapi import APIRouter, HTTPException, Request
from redis.exceptions import RedisError
from rq import Retry

from app.config import Settings
from app.extensions import get_whatsapp_queue
from app.jobs.tasks import processar_evento_whatsapp

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

# Tenta de novo (com espera crescente) se o job falhar por algo transitório
# (ex: banco momentaneamente indisponível) — sem isso, uma falha passageira
# perde a mensagem de vez em vez de só atrasar.
_RETRY_JOB = Retry(max=3, interval=[10, 30, 60])


@router.post("/whatsapp/{token}")
async def receber_whatsapp(token: str, request: Request) -> dict:
    settings: type[Settings] = request.app.state.settings

    # Validação rápida do token aqui, antes de tocar na fila — evita enfileirar
    # lixo de requisições não autenticadas. A validação completa do payload fica
    # por conta do worker (normalizar_evento_recebido), que também confere o token.
    if token != settings.WEBHOOK_SECRET_TOKEN:
        raise HTTPException(status_code=403, detail="token inválido")

    try:
        payload = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="payload inválido") from None

    try:
        get_whatsapp_queue().enqueue(
            processar_evento_whatsapp, payload, token, retry=_RETRY_JOB
        )
    except RedisError:
        # Redis fora do ar: devolve erro pra Evolution API tentar de novo
        # (ela já reenvia webhooks com falha) em vez de confirmar recebimento
        # de algo que não conseguimos nem colocar na fila.
        logger.exception("Falha ao enfileirar evento do webhook (Redis indisponível).")
        raise HTTPException(status_code=503, detail="fila indisponível, tente novamente") from None

    return {"status": "recebido"}
