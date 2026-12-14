---
name: Bot-Fiscal Painel
description: Transit-line wayfinding for a WhatsApp attendance queue — each setor is a line, each conversation a station.
colors:
  tinta: "#16222c"
  tinta-media: "#4c5a64"
  tinta-fraca: "#5c6670"
  fundo-porcelana: "#f6f4ef"
  superficie: "#fffdf9"
  superficie-elevada: "#ffffff"
  linha-fina: "#ddd7cc"
  linha-fina-forte: "#c6beb0"
  acao-hover: "#0f171e"
  perigo: "#9a3324"
  perigo-fundo: "#fbeae6"
  linha-fiscal: "#2d6a4f"
  linha-dp: "#9c4a1a"
  linha-contabil: "#1d4e89"
  linha-societario: "#6a4c93"
  linha-financeiro: "#a9790a"
  linha-irpf: "#ad1457"
  linha-quero-ser-cliente: "#5c6b70"
  linha-falar-com-analista: "#006d77"
typography:
  title:
    fontFamily: "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "22px"
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.4
  data:
    fontFamily: "'IBM Plex Mono', 'SFMono-Regular', Consolas, monospace"
    fontSize: "12px"
    fontWeight: 500
    letterSpacing: "0.01em"
rounded:
  base: "3px"
spacing:
  1: "4px"
  2: "8px"
  3: "12px"
  4: "16px"
  5: "24px"
  6: "32px"
  7: "48px"
components:
  button-primary:
    backgroundColor: "{colors.tinta}"
    textColor: "{colors.superficie}"
    rounded: "{rounded.base}"
    padding: "12px 16px"
    typography: "{typography.label}"
  button-primary-hover:
    backgroundColor: "{colors.acao-hover}"
    textColor: "{colors.superficie}"
    rounded: "{rounded.base}"
  button-danger:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.perigo}"
    rounded: "{rounded.base}"
    padding: "8px 12px"
    typography: "{typography.label}"
  button-ghost:
    backgroundColor: "{colors.superficie-elevada}"
    textColor: "{colors.tinta-media}"
    rounded: "{rounded.base}"
    padding: "4px 12px"
    typography: "{typography.label}"
  input:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.tinta}"
    rounded: "{rounded.base}"
    padding: "12px"
    typography: "{typography.body}"
  card-estacao:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.tinta}"
    rounded: "0"
    padding: "16px 24px"
---

# Design System: Bot-Fiscal Painel

## Overview

**Creative North Star: "Mapa de Linhas" (the transit line map)**

The queue is a metro network, not a SaaS ticket list. Each setor (Fiscal, DP,
Contábil, Societário, Financeiro, IRPF, Quero ser cliente, Falar com
analista) is a line with its own color; a conversation is a station a line
runs through, and transferring setor is changing lines. The surface this
world actually shipped in is deliberately restrained: a porcelain/paper
neutral field (`#f6f4ef`) and navy ink (`#16222c`) carry all structure and
text, and the eight line colors are spent only as small functional
signifiers — a rail trace, a station dot, a chat-bubble fill, a tab
underline — never as a decorative background field. This is a desktop tool
an attendant keeps open all day beside other work, not a landing page; it is
built to be legible for hours, not impressive for five seconds. It confirms
rejection of the generic helpdesk dashboard (gray sidebar + stat cards +
data-table) that the direction contract named as the thing being refused.

**Key Characteristics:**
- Porcelain-paper neutral field, navy ink structure, eight-line signaling palette spent sparingly.
- Humanist sans (Inter) for all running text; tabular monospace (IBM Plex Mono) for every number that means time, protocol or count.
- Flat by construction: hairline dividers and borders stand in for shadows everywhere, including on the two surfaces that still had drop-shadows at the last review (login card, transfer modal) — both now hairline.
- 3px corner radius system-wide; a near-square, not a fully square, form language.
- A single recurring "line trace" device — a short color bar or dot — is the one way a setor color enters the UI.

## Colors

The palette is a restrained neutral field with one accent-shaped reservation: eight line colors that exist only to signal "which setor," never to decorate.

### Primary
- **Navy Ink** (`#16222c`): the one ink color doing double duty as body text, structural headings, and the primary action/button color (`--cor-acao`). Hover state is a darker step, **Navy Ink Deep** (`#0f171e`).

### Neutral
- **Porcelain Field** (`#f6f4ef`): page background; a warm off-white, never pure white — the base the direction contract specified.
- **Paper Surface** (`#fffdf9`): resting background for rows/cards (station cards, chat input bar), a half-step warmer than the elevated surface.
- **Elevated Surface** (`#ffffff`): headers, rails, modals, hover state on station rows — the "closer to the light" layer in a flat system.
- **Ink Medium** (`#4c5a64`): secondary text — company names, field labels, helper copy.
- **Ink Weak** (`#5c6670`): tertiary text — message previews, timestamps, inactive tabs, empty-state copy. Darkened in the last fix round specifically to clear 4.5:1 (measured 5.3–5.9:1 depending on surface); this value is the accessibility floor, not a decorative choice.
- **Hairline** (`#ddd7cc`): the default divider/border weight — station dividers, header borders, chat frame borders.
- **Hairline Strong** (`#c6beb0`): the heavier border weight — input borders, card borders (login card, transfer modal, chat action buttons).

### Signal (the eight lines)
- **Linha Fiscal** (`#2d6a4f`), **Linha DP** (`#9c4a1a`), **Linha Contábil** (`#1d4e89`), **Linha Societário** (`#6a4c93`), **Linha Financeiro** (`#a9790a`), **Linha IRPF** (`#ad1457`), **Linha Quero Ser Cliente** (`#5c6b70`), **Linha Falar Com Analista** (`#006d77`): one color per setor, resolved at render time from `codigo` (not database id, so colors survive across environments). Used only as: the rail trace, the station-card marker dot + halo, the active-tab bottom accent via the current conversation's setor, the chat header's top border, and the sent-by-team chat bubble fill.
- **Danger** (`#9a3324` on `#fbeae6` fill): encerrar/destructive actions and inline error messages.

### Named Rules
**The Line Is Signal, Not Field Rule.** A setor color may fill a dot, a 4px trace, a 2–3px border accent, or a chat bubble that is itself a small shape — never a page background, a large card fill, or a hero panel. The build holds this rule with zero exceptions found across LoginPage, FilaPage, ChatPage, and all three shared components.

## Typography

**Body Font:** Inter (with system-ui, -apple-system, "Segoe UI", sans-serif fallback), self-hosted as a single variable woff2 covering weights 400–700 — the Google Fonts CDN link this build shipped with earlier was removed in the last fix round so a tool left open all day never depends on a third-party font request.
**Label/Mono Font:** IBM Plex Mono, self-hosted at weights 500 and 600, latin subset (covers Portuguese accents).

**Character:** a signage-grade humanist sans for every sentence an attendant reads, paired with a tabular monospace reserved strictly for numbers that are data, not prose — an echo of station/platform signage typography rather than a dashboard aesthetic.

### Hierarchy
- **Title** (700, 22px, 1.3 line-height, -0.01em): the single largest text in the build — the login `h1`. There is no larger display size anywhere; this is a working tool, not a marketing surface.
- **Body** (400, 14–15px, 1.5): running text — chat bubble copy, subtitles, modal help text. Page body text sits at 15px; most in-component copy at 14px.
- **Label** (600, 12–13px): buttons, tab labels, field labels, badges, station metadata (time, responsible-offline notice).
- **Data** (500–600, 11–12px, tabular-nums, 0.01em tracking, `.dado-tabular` utility class): every protocol/count/time/timestamp value in the system — queue counters, station "time in queue," chat message timestamps. Never used for prose.

### Named Rules
**The Platform Numerals Rule.** Any number that means a count, a protocol, or a point in time renders in IBM Plex Mono with tabular figures (`.dado-tabular`), never in Inter. This is applied without exception in the build (FilaPage tab counts, RailDeLinhas counter badge, EstacaoCard elapsed time, chat bubble timestamps).

## Layout

Desktop-first, single fixed-width content column pattern rather than a fluid dashboard grid: the queue list caps at 820px and the chat column at 720px, both centered in the remaining space next to a 208px fixed-width line rail. The line rail is context, not primary navigation — it lists every setor in the network but only the attendant's own setor is interactive and counted, matching the access-control reality that an attendant cannot act on other setores' conversations. Below a 640px breakpoint the rail is dropped entirely in favor of a compact inline line-indicator in the page header, because screen space goes to the queue itself, not to network context, on narrow viewports. Spacing follows a 7-step scale (4/8/12/16/24/32/48px) used consistently for padding and gaps; no ad hoc spacing values were found outside this scale.

## Elevation & Depth

Flat by construction, with hairlines standing in for shadows everywhere. This was not always true: the last fix round specifically converted the login card and the transfer modal from a drop-shadow to a hairline border (`1px solid` hairline-strong) to bring them in line with the rest of the system, and no drop-shadow remains anywhere in the shipped CSS. The one soft visual exception is the station-card marker dot, which carries a soft `color-mix` halo ring (not an offset shadow) as a deliberate "node glow" — a wayfinding device consistent with the map metaphor, not a lapse into generic card elevation.

### Named Rules
**The Hairline, Not Shadow Rule.** Every floating or bordered surface (cards, modals, inputs, headers) is separated from its background with a 1px hairline border, never a `box-shadow`. The marker-dot halo is the one sanctioned exception, and it is a glow, not an offset shadow.

## Shapes

A single 3px radius (`--raio`) is used everywhere a corner is rounded — buttons, inputs, badges, modals, cards — producing a near-square, signage-like form language rather than a fully square (0px) one; the direction contract's "cantos retos" (straight corners) language lands in the build as this very small, almost-imperceptible radius rather than literal zero. The one circular form in the system is the 10px station marker dot. Rectangular "line trace" bars (4×20px in the rail, 18×4px in the transfer modal, 12×3px in the mobile header indicator) are the recurring signature shape carrying the line-color signal across every screen.

## Components

### Buttons
- **Shape:** 3px radius, no border on primary/danger-ghost pairing described below.
- **Primary** (`button-primary`): navy ink background (`#16222c`), paper-white text, 12–16px padding, 13px/600 label type. Used for the one primary action per screen (Entrar, Assumir, Enviar).
- **Hover:** background steps to Navy Ink Deep (`#0f171e`); no transform, no shadow — just a tonal shift.
- **Danger** (`chat-acao-perigo`): outline-style — danger-colored border and text on a paper surface, filling to the danger-tint background (`#fbeae6`) on hover. Reserved for Encerrar.
- **Ghost/Secondary** (`chat-acao-secundaria`, `fila-topo__sair`, modal cancel): hairline-strong border or no border, ink-medium text, transparent/surface background. Used for Transferir, Sair, and modal dismissal.

### Cards / Containers
- **Corner Style:** 3px on true containers (login card, modal); station rows are flush (no radius, divided by hairlines instead, like a continuous platform list).
- **Background:** paper surface at rest, elevated surface on hover (station rows) or by default (headers, rails, modals).
- **Shadow Strategy:** none — see Elevation & Depth. Hairline border on true containers.
- **Border:** hairline-strong (`#c6beb0`) on login card and transfer modal; hairline (`#ddd7cc`) as the row divider between stations.
- **Internal Padding:** 16–24px (`--espaco-4`/`--espaco-5`) for cards; 16px×24px for station rows.

### Inputs / Fields
- **Style:** hairline-strong border, 3px radius, paper-surface background, 12px padding.
- **Focus:** 2px solid navy-ink outline, 1–2px offset — a visible focus ring added system-wide (buttons and tab-stops too, via `:focus-visible`) in the last fix round, not just on text inputs.

### Navigation
- **Rail de Linhas** (left rail, FilaPage only): vertical list of every setor; a 4×20px color trace at ~35% opacity per inactive line, full opacity plus a tinted background on the attendant's own active line, with a mono-numeral count badge that only the active line carries. 13px/600 label type throughout; no icons.
- **Tabs** (fila-abas): text labels with a 2px bottom border in navy ink on the active tab; inactive tabs use ink-weak text. No background pill, no icon.
- **Back navigation**: a plain text link (`← Fila`) in ink-medium, 13px/600 — a typographic arrow character, not an icon glyph or icon-font system.

### Line Trace (signature component)
A short rectangular bar filled with a setor's line color (`--cor-linha`), rendered at different dimensions per context: 4×20px rail segment, 18×4px transfer-option segment, 12×3px mobile header segment, and a row of six as the login screen's un-labeled legend strip. It is the one shape in the system whose sole job is to carry the line-color signal, and it recurs in every place a setor needs to be named without a decorative field. Chat bubbles sent by the attendant also adopt the active conversation's line color as a fill — the same signal, at message-bubble scale — making the "line" metaphor legible inside the conversation itself, not just in the chrome around it.

## Do's and Don'ts

### Do:
- **Do** resolve every setor color through `corDaLinha(codigo)`, keyed by the stable `codigo` string, never by database id.
- **Do** use the 7-step spacing scale (4/8/12/16/24/32/48px) for all padding and gaps; no other spacing values appear in the build.
- **Do** render every count, protocol, or timestamp in IBM Plex Mono with tabular figures via `.dado-tabular`.
- **Do** keep floating/bordered surfaces on a hairline border, never a `box-shadow`.
- **Do** give every interactive element a visible `:focus-visible` outline (2px solid navy ink, 2px offset) — this is global, not input-only.

### Don't:
- **Don't** fill a background, large card, or hero panel with a setor line color — it is a signal device (dot, trace, border accent, bubble), never a field.
- **Don't** reintroduce a drop-shadow on login, modal, or any floating surface; the build corrected this exact drift once already.
- **Don't** use icon fonts, SVG icon packs, or glyph icon systems — the build has none, and the one arrow ("← Fila") is typographic text, not an icon component.
- **Don't** add a kicker/eyebrow label above headings or an uppercase display face — the build uses none, and that absence is load-bearing for the tool-not-showcase character the product calls for.
