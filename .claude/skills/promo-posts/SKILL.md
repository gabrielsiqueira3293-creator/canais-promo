---
name: promo-posts
description: >-
  Escreve os posts dos canais de promoção no WhatsApp (pacote canal-promo): título curto do produto, gancho de
  uma linha por categoria, formato do WhatsApp (*negrito*, ~riscado~), preço à vista e parcelado, cupom, selo de
  menor preço, link de afiliado e aviso de afiliado; também posts especiais (setup completo, kit upgrade,
  "vale a pena?", comparação, enquete, aquecimento de Black Friday, boas-vindas). Use quando pedirem "escreve os
  ganchos", "melhora o texto dos posts", "post de setup completo", "faz uma enquete pro canal", "muda o
  texto padrão", ou quando a fila estiver pronta para revisar.
---

# Texto dos posts

O texto padrão sai do `promo/lib/posts.py`. O trabalho do Claude é o que o script não sabe fazer bem: o **título
curto** (nome de loja é enorme e cheio de código) e o **gancho** (uma linha que diz por que essa oferta importa).

## 1. Em lote, todo dia

```bash
python3 promo/lib/promo.py ganchos exportar     # gera promo/fila/AAAA-MM-DD/ganchos.json
# preencha titulo_curto e gancho de cada item (leia titulo_loja, categoria, preco e motivos)
python3 promo/lib/promo.py ganchos aplicar      # refaz textos e cartões e o painel
```
Um post só: `promo.py reescrever <id> --gancho "…" --titulo "…"`.

## 2. Título curto

- Até ~45 caracteres. Tipo + modelo + o que diferencia: "RTX 4060 8GB Gigabyte Windforce", "SSD Kingston NV3 1TB
  NVMe", "Monitor LG UltraGear 27\" 180Hz IPS".
- Corte código de peça, "Gamer" repetido, lista de especificações, "Lançamento", "Original", "Envio imediato".
- Nunca mude o produto: capacidade, versão (Ti, Super, Pro, Max) e geração ficam.
- No estilo **curto** (padrão) o título vai normal, depois do ✅. No estilo **completo** ele vai em MAIÚSCULAS na
  primeira linha (`titulo_maiusculo`).

## 3. Gancho (uma linha)

Fórmulas por objetivo, exemplos e o que é proibido em `references/copy.md`. O essencial:
- Diz **para quem** ou **para quê**: "Roda tudo em Full HD no ultra.", "Upgrade que tira o PC velho do HD.",
  "Pra quem vive em call: microfone que não chia."
- Ou dá **contexto de preço** sem repetir o selo: "Voltou ao preço de antes da alta.", "R$ 300 abaixo do normal."
- Escreva em letra normal, sem emoji e sem ponto de exclamação: no estilo **curto** o script põe o gancho em
  CAIXA ALTA como chamada da legenda (ex.: "Churrasco aceso sem sofrer" → *CHURRASCO ACESO SEM SOFRER*). Por isso,
  no curto, até ~45 caracteres; no completo, até ~70.
- Proibido: inventar desempenho ("roda tudo no 4K" numa placa de entrada), urgência falsa, comparação com loja
  concorrente, "melhor do Brasil".
- Sem gancho bom? Deixe vazio: o script põe um gancho de reserva da categoria.

## 4. A estrutura do post

Dois estilos, por canal em `canais.json`: `"estilo": "curto"` (padrão) ou `"completo"`.

**Curto (padrão)**: a imagem é a **foto do produto como está no site da loja** (`"imagem": "original"`: o mesmo
arquivo, sem margem, recorte nem texto por cima) e a legenda é enxuta:
```
*RODA TUDO EM FULL HD NO ULTRA*

✅ RTX 4060 8GB Gigabyte Windforce
🔥 ~R$ 2.329,90~ POR *R$ 1.899,90* no PIX
💳 em até 10x de R$ 209,90 sem juros
📉 Menor preço em 90 dias

🛒 KaBuM!: <link de afiliado>
_Link de afiliado · preço de 12/12 às 09:05_
```

**Completo**: imagem em cartão com a cor do canal (`"imagem": "cartao"`) e o texto longo:
```
🎮 *RTX 4060 8GB GIGABYTE WINDFORCE*
Roda tudo em Full HD no ultra sem estourar o orçamento.

~R$ 2.329,90~
💰 *R$ 1.899,90* no PIX
💳 10x de R$ 209,90 sem juros
🎟️ Cupom: *HARDWARE10*
🚚 Frete grátis
📉 Menor preço em 90 dias

🛒 KaBuM!: <link de afiliado>

_Preço conferido em 12/12 às 09:05; pode mudar a qualquer momento._
_Link de afiliado: o preço é o mesmo pra você e o canal ganha uma comissão._
```
Nos dois, cada linha só aparece se houver o dado (cupom, frete, riscado, selo). O riscado vem da curadoria (preço
real), nunca digitado. Sem foto da loja, o post usa o cartão no lugar.

Personalize por canal em `canais.json`: `imagem` (`original`, `foto` = a foto num quadrado branco, `cartao` ou `null`), `assinatura` (ex.: "📲 Mais
hardware: <link>"), `aviso_curto` / `aviso_afiliado` (pode encurtar, não pode tirar), e no completo `emoji`,
`emoji_por_categoria` e `titulo_maiusculo`. A hora do preço sai da hora em que a oferta foi coletada e é
atualizada pelo `conferir`; só desligue (`"mostrar_hora_preco": false`) em canal sem link da Amazon.

**Aviso e link.** `"aviso_no_post": false` tira a linha "Link de afiliado" do post; nesse caso a descrição do canal
tem de dizer que os links são de afiliado (o modelo da descrição já diz) e, para links da Amazon, confira se o
programa exige o aviso em cada post. Sem link de afiliado ainda, `regras.json → "link_faltando": "espaco"` monta o
post assim mesmo, terminando em `🛒 KaBuM!: [link]` para colar o link na hora; `"loja"` usa o link normal da loja,
sem comissão, para o canal ter conteúdo e crescer enquanto a conta não sai (some sozinho quando a loja é ligada).
O padrão, `"pular"`, não monta.

## 5. Posts especiais (fora da fila automática)

Use de vez em quando para dar vida ao canal (moldes em `references/copy.md`):
- **Setup completo / kit**: 3 a 5 ofertas do dia que combinam ("Setup gamer por menos de R$ 4 mil"), cada item
  com preço e link.
- **"Vale a pena?"**: um produto muito pedido, 3 linhas de prós e contras honestos, preço justo e o link.
- **Comparação**: dois modelos do mesmo preço, para quem cada um serve.
- **Enquete** (recurso nativo do Canal): "Qual upgrade você quer ver em oferta?". A resposta orienta os vigiados.
- **Aquecimento de data forte**: "Black Friday chegando: o que separamos para vigiar" (sem preço inventado).
- **Boas-vindas fixada**: modelo na skill promo-setup.

Para postar um especial: escreva o texto, mostre para a pessoa e, se ela aprovar, entregue pronto para colar
(não precisa passar pela fila). Links de afiliado de cada item: `python3 promo/lib/links.py <url> --canal <id>`.
