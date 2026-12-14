"""Cria a instância do WhatsApp na Evolution API (se ainda não existir) e salva
o QR code de pareamento num PNG.

Hoje isso também está disponível direto no painel (aba "Conectar número",
só para atendentes admin) via `GET /painel/whatsapp/qrcode` — este script é
o fallback pra bootstrap inicial, antes de ter um admin cadastrado, ou pra
quem preferir a linha de comando.

Uso:
    docker compose exec backend python -m scripts.parear_whatsapp
    docker compose cp backend:/tmp/qrcode_whatsapp.png ./qrcode_whatsapp.png

Abra o PNG e escaneie com o WhatsApp do número do escritório (Aparelhos
conectados > Conectar um aparelho) em até ~30s, antes do QR expirar.
"""

import base64

from app.config import Settings
from app.providers.evolution_api import EvolutionApiProvider

CAMINHO_QRCODE = "/tmp/qrcode_whatsapp.png"


def main() -> None:
    provedor = EvolutionApiProvider(
        base_url=Settings.EVOLUTION_BASE_URL,
        api_key=Settings.EVOLUTION_API_KEY,
        instance_name=Settings.EVOLUTION_INSTANCE_NAME,
        webhook_secret_token=Settings.WEBHOOK_SECRET_TOKEN,
    )
    webhook_url = f"http://backend:5000/webhooks/whatsapp/{Settings.WEBHOOK_SECRET_TOKEN}"

    qrcode_base64 = provedor.obter_qrcode_pareamento(webhook_url)
    if not qrcode_base64:
        print("Resposta sem QR code (talvez já esteja conectado).")
        return

    with open(CAMINHO_QRCODE, "wb") as arquivo:
        arquivo.write(base64.b64decode(qrcode_base64))

    print(f"QR code salvo em {CAMINHO_QRCODE} (dentro do container).")
    print(f"Copie pra fora com: docker compose cp backend:{CAMINHO_QRCODE} ./qrcode_whatsapp.png")
    print("Abra o arquivo e escaneie com o WhatsApp do número do escritório em até ~30s.")


if __name__ == "__main__":
    main()
