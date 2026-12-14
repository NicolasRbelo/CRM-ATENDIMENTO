import base64
from datetime import datetime, timezone

import requests

from app.providers.base import (
    EventoWhatsApp,
    MidiaBaixada,
    ProvedorError,
    ProvedorWhatsApp,
    StatusConexao,
    TokenInvalidoError,
)

# Mapeamento dos tipos de mensagem do Baileys (usados pela Evolution API) para
# os tipos internos. Confirmado empiricamente contra uma instância real (v2.3.8)
# para texto/criação de instância; os nomes de mídia seguem a convenção pública
# documentada em doc.evolution-api.com — ainda não testados contra uma mensagem
# de mídia real (marcado como TODO).
_TIPOS_MIDIA = {
    "imageMessage": "imagem",
    "documentMessage": "documento",
    "audioMessage": "audio",
    "videoMessage": "video",
}
_TIPOS_MIDIA_REVERSO = {v: k.replace("Message", "") for k, v in _TIPOS_MIDIA.items()}

# Payload de `connection.update` confirmado contra uma instância real (v2.3.8):
# {"event": "connection.update", "data": {"state": "open"|"connecting"|"close",
# "statusReason": <int>, "wuid": ..., "profileName": ...}} — ver
# docs/evolution-api-notes.md. `lastDisconnect` (convenção pública/Baileys) não
# apareceu num reconnect normal; mantido como fallback pra quando a sessão cai
# de fato com erro (ainda não observado).
_ESTADOS_CONEXAO = {
    "open": "aberta",
    "connecting": "conectando",
    "close": "fechada",
}


class EvolutionApiProvider(ProvedorWhatsApp):
    """Adaptador para a Evolution API (Node.js, evoapicloud/evolution-api).

    Endpoints e header de autenticação (`apikey`) confirmados contra uma
    instância real rodando localmente (v2.3.8): POST /instance/create,
    GET /instance/connect/{instance}, POST /message/sendText/{instance}.
    O payload exato do webhook e o endpoint de download de mídia NÃO foram
    confirmados contra uma mensagem real — ver TODO(evolution-api) e
    docs/evolution-api-notes.md antes de depender disso em produção.
    `connection.update` (normalizar_evento_status) foi confirmado contra
    reconexões reais (`state`/`statusReason`); a queda por bloqueio/logout
    real (payload com `lastDisconnect`) ainda não foi observada.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        instance_name: str,
        webhook_secret_token: str,
        timeout: int = 15,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._instance = instance_name
        self._webhook_secret_token = webhook_secret_token
        self._timeout = timeout

    def _headers(self) -> dict:
        return {"apikey": self._api_key, "Content-Type": "application/json"}

    def _post(self, caminho: str, corpo: dict) -> requests.Response:
        # Traduz qualquer falha de rede (DNS, conexão recusada, timeout) em
        # ProvedorError — sem isso, uma Evolution API fora do ar vira um 500
        # sem tratamento em vez de um erro previsível pra quem chama.
        try:
            return requests.post(
                f"{self._base_url}{caminho}",
                json=corpo,
                headers=self._headers(),
                timeout=self._timeout,
            )
        except requests.RequestException as exc:
            raise ProvedorError(f"Falha de conexão com a Evolution API: {exc}") from exc

    def _get(self, caminho: str) -> requests.Response:
        try:
            return requests.get(
                f"{self._base_url}{caminho}", headers=self._headers(), timeout=self._timeout
            )
        except requests.RequestException as exc:
            raise ProvedorError(f"Falha de conexão com a Evolution API: {exc}") from exc

    def obter_qrcode_pareamento(self, webhook_url: str) -> str | None:
        """Cria a instância (se ainda não existir) ou pede uma reconexão pra
        uma já existente, e devolve o QR code em base64 (sem o prefixo
        "data:...") pra exibir direto no painel — mesma lógica usada por
        scripts/parear_whatsapp.py, só que reaproveitável sem precisar de
        `docker exec`. Retorna None quando a resposta não trouxer QR (ex:
        instância já conectada)."""
        webhook = {
            "url": webhook_url,
            "byEvents": False,
            # CONNECTION_UPDATE alimenta o aviso de queda/bloqueio do WhatsApp
            # no painel (app/jobs/tasks.py::_processar_status_conexao).
            "events": ["MESSAGES_UPSERT", "CONNECTION_UPDATE"],
        }
        resp = self._post(
            "/instance/create",
            {
                "instanceName": self._instance,
                "qrcode": True,
                "integration": "WHATSAPP-BAILEYS",
                "webhook": webhook,
            },
        )
        if resp.status_code == 403 and "already in use" in resp.text.lower():
            # Instância já existe: /instance/create não roda de novo, então o
            # webhook configurado lá (ex: de uma versão antiga sem
            # CONNECTION_UPDATE) não se atualiza sozinho — reafirma aqui.
            self._post(f"/webhook/set/{self._instance}", {"webhook": {**webhook, "enabled": True}})
            resp = self._get(f"/instance/connect/{self._instance}")

        if not resp.ok:
            raise ProvedorError(f"Evolution API retornou {resp.status_code}: {resp.text[:300]}")

        data = resp.json()
        base64_png = (data.get("qrcode") or {}).get("base64") or data.get("base64")
        if not base64_png:
            return None
        return base64_png.split(",", 1)[1] if "," in base64_png else base64_png

    def enviar_texto(self, telefone: str, texto: str) -> str:
        resp = self._post(
            f"/message/sendText/{self._instance}", {"number": telefone, "text": texto}
        )
        return self._extrair_message_id(resp)

    def enviar_midia(
        self, telefone: str, conteudo: bytes, mimetype: str, legenda: str | None = None
    ) -> str:
        # TODO(evolution-api): confirmar contra a instância real — a convenção
        # pública usa "mediatype" (image/video/document) e "media" em base64.
        mediatype = mimetype.split("/")[0] if "/" in mimetype else "document"
        if mediatype not in ("image", "video", "audio"):
            mediatype = "document"
        resp = self._post(
            f"/message/sendMedia/{self._instance}",
            {
                "number": telefone,
                "mediatype": mediatype,
                "mimetype": mimetype,
                "media": base64.b64encode(conteudo).decode("ascii"),
                "caption": legenda or "",
            },
        )
        return self._extrair_message_id(resp)

    def _extrair_message_id(self, resp: requests.Response) -> str:
        if not resp.ok:
            raise ProvedorError(
                f"Evolution API retornou {resp.status_code}: {resp.text[:300]}"
            )
        data = resp.json()
        # TODO(evolution-api): confirmar o nome exato do campo com uma mensagem real.
        message_id = data.get("key", {}).get("id") or data.get("messageId") or data.get("id")
        if not message_id:
            raise ProvedorError(f"Resposta sem message_id reconhecível: {data}")
        return str(message_id)

    def baixar_midia(self, midia_referencia: str) -> MidiaBaixada:
        # TODO(evolution-api): endpoint e payload NÃO confirmados contra uma
        # mensagem de mídia real. Convenção pública: POST
        # /chat/getBase64FromMediaMessage/{instance} com a mensagem original
        # (campo "key" do evento) no corpo. `midia_referencia` carrega esse
        # objeto já serializado em JSON (ver normalizar_evento_recebido).
        import json

        mensagem_original = json.loads(midia_referencia)
        resp = self._post(
            f"/chat/getBase64FromMediaMessage/{self._instance}",
            {"message": mensagem_original, "convertToMp4": False},
        )
        if not resp.ok:
            raise ProvedorError(f"Falha ao baixar mídia ({resp.status_code}): {resp.text[:300]}")
        data = resp.json()
        base64_conteudo = data.get("base64")
        if not base64_conteudo:
            raise ProvedorError(f"Resposta sem conteúdo base64: {data}")
        return MidiaBaixada(
            conteudo=base64.b64decode(base64_conteudo),
            mimetype=data.get("mimetype", "application/octet-stream"),
            nome_sugerido=data.get("fileName", "midia"),
        )

    def normalizar_evento_recebido(
        self, payload: dict, token_recebido: str
    ) -> EventoWhatsApp | None:
        if token_recebido != self._webhook_secret_token:
            raise TokenInvalidoError("Token do webhook não corresponde ao configurado.")

        evento = str(payload.get("event") or "").lower()
        if evento != "messages.upsert":
            # Outros eventos (connection.update, qrcode.updated, etc) não
            # entram no fluxo do bot nesta fase.
            return None

        data = payload.get("data") or {}
        key = data.get("key") or {}

        if key.get("fromMe"):
            # Eco de mensagem que nós mesmos enviamos — não processar de novo.
            return None

        message_id = key.get("id")
        remote_jid = key.get("remoteJid")
        if not message_id or not remote_jid:
            raise ProvedorError(f"Payload de webhook sem id/remetente reconhecível: {payload}")

        if str(remote_jid).endswith("@g.us"):
            # Mensagem de grupo — confirmado com um grupo real: o remoteJid é o
            # JID do grupo (ex: "1203...@g.us"), não o número de quem mandou.
            # O bot é só para atendimento 1:1; nunca deve responder em grupo.
            return None

        telefone = str(remote_jid).split("@")[0]

        mensagem = data.get("message") or {}
        texto = (
            mensagem.get("conversation")
            or mensagem.get("extendedTextMessage", {}).get("text")
        )

        tipo_bruto = data.get("messageType") or ""
        tipo = _TIPOS_MIDIA.get(tipo_bruto, "texto")

        midia_referencia = None
        if tipo != "texto":
            import json

            midia_referencia = json.dumps(key)

        timestamp = data.get("messageTimestamp")
        recebido_em = (
            datetime.fromtimestamp(timestamp, tz=timezone.utc)
            if timestamp
            else datetime.now(timezone.utc)
        )

        return EventoWhatsApp(
            message_id=str(message_id),
            telefone=telefone,
            tipo=tipo,
            texto=texto,
            midia_referencia=midia_referencia,
            nome_contato=data.get("pushName"),
            recebido_em=recebido_em,
        )

    def normalizar_evento_status(
        self, payload: dict, token_recebido: str
    ) -> StatusConexao | None:
        if token_recebido != self._webhook_secret_token:
            raise TokenInvalidoError("Token do webhook não corresponde ao configurado.")

        evento = str(payload.get("event") or "").lower()
        if evento != "connection.update":
            return None

        data = payload.get("data") or {}
        estado_bruto = str(data.get("state") or "").lower()
        estado = _ESTADOS_CONEXAO.get(estado_bruto, "desconhecido")

        # Confirmado contra uma queda real: `statusReason` vem preenchido com
        # 200 em TODO evento (até "open" saudável) — não é motivo de nada, é só
        # o código do último status HTTP-like da sessão. Só vale como detalhe
        # quando sinaliza algo fora do normal.
        ultima_desconexao = data.get("lastDisconnect") or {}
        status_reason = data.get("statusReason")
        detalhe = ultima_desconexao.get("error") or (
            status_reason if status_reason not in (None, 200) else None
        )
        motivo = str(detalhe)[:200] if detalhe else None

        return StatusConexao(estado=estado, motivo=motivo)
