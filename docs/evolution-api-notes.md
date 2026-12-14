# Evolution API — notas de integração (versão fixada: v2.3.8)

Histórico: a Fase 1 começou com a **Evolution Go**, mas essa API exige registrar
uma licença num serviço de terceiro (`license.evolutionfoundation.com.br`) antes
de funcionar — bloqueio total sem isso. Migramos para a **Evolution API**
(Node.js, mesmo grupo — "Evolution Foundation" — mas sem bloqueio de ativação).

## Licenciamento (ler antes de ir pra produção)

Apache 2.0 com condição adicional: é preciso manter um **aviso visível no
sistema** de que usa Evolution API, ou obter licença comercial pra removê-lo.
Isso precisa entrar no painel (Fase 2) — ex: um rodapé discreto. Contato de
licenciamento: suporte@evofoundation.com.br.

## O que foi confirmado contra uma instância real (local, v2.3.8)

| Operação | Chamada | Confirmado? |
|---|---|---|
| Health check | `GET /` | ✅ retorna `{"message": "Welcome...", "version": "2.3.8", ...}` |
| Auth | header `apikey: <AUTHENTICATION_API_KEY>` | ✅ sem ele retorna 401 |
| Listar instâncias | `GET /instance/fetchInstances` | ✅ |
| Criar instância | `POST /instance/create` body `{instanceName, qrcode, integration: "WHATSAPP-BAILEYS", webhook: {url, byEvents, events}}` | ✅ retorna QR code em `qrcode.base64` |
| Deletar instância | `DELETE /instance/delete/{instance}` | ✅ (mas `fetchInstances` pode continuar listando a instância com `connectionStatus: "close"` por um tempo — não é bug nosso) |
| Enviar texto | `POST /message/sendText/{instance}` body `{number, text}` | ✅ **confirmado com o número pareado de verdade**: retorna 201 e `{"key": {"id": "...", "remoteJid": "...", "fromMe": true}, "status": "PENDING", "message": {"conversation": "..."}, ...}` — `key.id` é o campo certo pro message_id (já é o que `_extrair_message_id` lê) |
| Parear instância (QR) | `POST /instance/create` ou `GET/POST /instance/connect/{instance}` | ✅ **pareado com um WhatsApp real** (ver seção de pareamento) |
| Status da conexão | `GET /instance/connectionState/{instance}` | ✅ retorna `{"instance": {"instanceName": "...", "state": "open"}}` quando conectado |

## O que NÃO foi confirmado ainda (TODO, marcado no código)

- Payload real do webhook `messages.upsert` para uma mensagem **recebida**
  (hoje implementado com base na convenção pública documentada; o que
  testamos foi só envio, não recebimento).
- Endpoint de download de mídia (`/chat/getBase64FromMediaMessage/{instance}`)
  — também baseado em convenção pública, não testado.
- Formato de `sendMedia` (campo `mediatype`, `media` em base64 vs URL).

## Recebimento confirmado contra mensagens reais

Pareamos um número real por alguns minutos e recebemos mensagens de verdade
(inclusive de um grupo). Confirmado:
- O payload de `messages.upsert` bate exatamente com o que
  `normalizar_evento_recebido` espera (`data.key.id`, `data.key.remoteJid`,
  `data.message.conversation`, `data.messageType`, `data.pushName`).
- **Mensagem de grupo**: `remoteJid` é o JID do **grupo**
  (`<id>@g.us`), não o número de quem mandou — e isso fazia o bot
  responder dentro do grupo. Corrigido: `normalizar_evento_recebido` agora
  ignora qualquer `remoteJid` terminado em `@g.us` (ver teste
  `test_mensagem_de_grupo_e_ignorada`). O bot é só para atendimento 1:1.
- Várias mensagens em sequência rápida (de números diferentes) ficam
  serializadas pelo worker RQ (um processo, uma mensagem por vez) — isso é
  esperado nesse desenho, não é bug. Se o volume real exigir, dá pra escalar
  rodando mais réplicas do serviço `worker` no docker-compose.

**Antes de depender disso em produção**: pareie um número de teste (ver
`scripts/parear_whatsapp.py`), mande uma mensagem de verdade pra ele, e
confira o payload que chega em `/webhooks/whatsapp/<token>` contra o que
`app/providers/evolution_api.py::normalizar_evento_recebido` espera.

## Armadilha real que já pegamos (documentando pra não repetir)

`DATABASE_SAVE_DATA_INSTANCE=false` (que parecia uma boa ideia de minimização
de dados, no mesmo espírito do `DATABASE_SAVE_MESSAGES=false` da Evolution Go)
**quebra a criação de instância** com
`TypeError: Cannot read properties of undefined (reading 'state')` — a
aplicação depende de persistir o estado da instância no Postgres interno dela.
O `docker-compose.yml` já está com `DATABASE_SAVE_DATA_INSTANCE=true` e usa
`DATABASE_SAVE_DATA_CHATS/CONTACTS/HISTORIC/LABELS=false` pra minimizar
duplicação de dados sem causar esse erro.

## Pareamento do número do WhatsApp

```powershell
docker compose exec backend python -m scripts.parear_whatsapp
docker compose cp backend:/tmp/qrcode_whatsapp.png ./qrcode_whatsapp.png
```
Abra `qrcode_whatsapp.png` e escaneie com o WhatsApp do número do escritório
(Aparelhos conectados > Conectar um aparelho) em até ~30 segundos.

### Bug conhecido: `stream:error code 515` ao parear

Nas primeiras tentativas de pareamento o QR era escaneado mas o WhatsApp
respondia "não foi possível conectar", e o log da Evolution API mostrava
`{"fullErrorNode":{"tag":"stream:error","attrs":{"code":"515"}}}`. Isso é um
bug **conhecido e, até a versão testada, não resolvido no upstream**
(Baileys/Evolution API — issues #2090, #2437, #2553 no GitHub da
evolution-foundation), ligado a uma mudança da própria WhatsApp no registro
de dispositivo (~julho/2026). Workaround que funcionou aqui: fixar a versão
do WhatsApp Web via env var no `docker-compose.yml`:

```yaml
CONFIG_SESSION_PHONE_VERSION: "2.3000.1033773198"
```

Se voltar a falhar numa versão futura da imagem, essa é a primeira coisa a
checar/ajustar (procurar a versão mais recente reportada como funcionando
nas issues do repositório).
