# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

React + Vite + TypeScript, socket.io-client (decidido no início do projeto —
ver CLAUDE.md). Consome a API FastAPI do Bot-Fiscal, já construída: login
JWT, fila por setor via REST, eventos em tempo real via Socket.IO (namespace
`/painel`, sala `setor-<id>`).

## Users

Atendentes de um escritório de contabilidade brasileiro, organizados por
setor: Fiscal, Departamento Pessoal, Contábil, Societário, Financeiro,
Imposto de Renda PF. Cada atendente trabalha numa tela de computador durante
o expediente, respondendo conversas de WhatsApp de empresas clientes do
escritório que um bot já triou e roteou para o setor certo antes de chegar a
um humano.

## Product Purpose

Painel web onde o atendente vê a fila de conversas do seu setor, assume uma
conversa, troca mensagens em tempo real com o cliente pelo WhatsApp, transfere
a conversa para outro setor/atendente quando necessário, e encerra a conversa
quando o atendimento termina. É a contraparte humana do bot de triagem (Fase
1, já construído e testado) — o bot decide a fila, o painel é onde o humano
trabalha essa fila.

## Positioning

Diferente de uma ferramenta de helpdesk genérica: a fila já chega pré-triada e
roteada por setor/carteira pelo bot (identificação da empresa cliente por
CNPJ, escolha de setor, fallback para quem está online com menos conversas
abertas) — o atendente não perde tempo categorizando ou descobrindo quem é o
cliente; isso já vem resolvido antes de a conversa aparecer na fila.

## Operating Context

Uso interno, diário, em horário comercial, por um número pequeno de
atendentes (um escritório de contabilidade, não uma operação de call center
grande). Cada atendente pertence a um setor. O painel precisa funcionar bem
como uma janela de desktop aberta o dia inteiro ao lado de outras ferramentas
de trabalho — não é uma vitrine, é uma ferramenta de uso prolongado.

## Capabilities and Constraints

- Login com JWT.
- Fila de conversas por setor (`conversas.estado = NA_FILA`), com sinalização
  de quem é o responsável da carteira quando esse responsável está offline
  (`responsavel_sinalizado_id`).
- Assumir conversa (`EM_ATENDIMENTO`).
- Chat em tempo real via Socket.IO (evento `nova_mensagem`, namespace
  `/painel`, sala `setor-<id>` — já emitido pelo backend).
- Transferir conversa para outro setor ou atendente.
- Encerrar conversa (`ENCERRADO`).
- Controle de acesso por setor: um atendente só vê/age nas conversas do
  próprio setor (decisão de segurança já registrada no backend).
- Restrição de licenciamento: a Evolution API (provedor de WhatsApp usado no
  backend) exige um aviso visível no sistema de que está em uso, ou licença
  comercial para removê-lo — esse aviso precisa aparecer em algum lugar do
  painel (ex: rodapé discreto).
- LGPD: conteúdo de mensagem e CPF/CNPJ não vão para log de aplicação no
  backend; o frontend não deve introduzir telemetria que contorne isso.

## Brand Commitments

Nenhuma marca específica — identidade visual neutra e profissional, sem logo
ou nome de empresa cliente. "Bot-Fiscal" é o nome de trabalho do projeto; pode
aparecer no painel sem compromisso de ser o nome final voltado ao usuário.

## Evidence on Hand

Nenhum asset visual (sem logo, sem screenshots de referência). O backend
(Fase 1) já existe e está testado em produção local; não há frontend nem
design system ainda — este é um projeto greenfield para a interface.

## Product Principles

- Reduzir fricção do atendente: a fila e a identificação do cliente já vêm
  resolvidas pelo bot — o painel não deve pedir de novo o que o sistema já sabe.
- Clareza de estado acima de tudo: em que setor, de quem é a conversa, se o
  responsável real está offline — sempre visível, nunca escondido num clique extra.
- Ferramenta de uso prolongado, não uma vitrine: precisa ser confortável de
  olhar por horas, não "impressionante" por 5 segundos.
- Confiabilidade percebida: o estado em tempo real (mensagem enviada,
  entregue, nova mensagem chegando) precisa ser comunicado sem ambiguidade.

## Accessibility & Inclusion

Nenhum requisito específico levantado; seguir boas práticas padrão de
contraste e navegação por teclado, dado o uso profissional prolongado em
desktop.
