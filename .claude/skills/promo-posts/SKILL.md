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
- O texto do post vai em MAIÚSCULAS na primeira linha (padrão do canal: `titulo_maiusculo`); o cartão usa o título
  normal.

## 3. Gancho (uma linha)

Fórmulas por objetivo, exemplos e o que é proibido em `references/copy.md`. O essencial:
- Diz **para quem** ou **para quê**: "Roda tudo em Full HD no ultra.", "Upgrade que tira o PC velho do HD.",
  "Pra quem vive em call: microfone que não chia."
- Ou dá **contexto de preço** sem repetir o selo: "Voltou ao preço de antes da alta.", "R$ 300 abaixo do normal."
- Máximo ~70 caracteres, sem emoji (o emoji já está no título), sem exclamação tripla, sem CAIXA ALTA.
- Proibido: inventar desempenho ("roda tudo no 4K" numa placa de entrada), urgência falsa, comparação com loja
  concorrente, "melhor do Brasil".
- Sem gancho bom? Deixe vazio: o script põe um gancho de reserva da categoria.

## 4. A estrutura do post (padrão)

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
Cada linha só aparece se houver o dado. O riscado vem da curadoria (preço real), nunca digitado.
Personalize por canal em `canais.json`: `emoji`, `emoji_por_categoria`, `titulo_maiusculo`, `assinatura`
(ex.: "📲 Mais hardware: <link>") e `aviso_afiliado` (pode encurtar, não pode tirar). A linha da hora do preço sai da hora em que a oferta foi
coletada e é atualizada pelo `conferir`; só desligue (`"mostrar_hora_preco": false`) em canal sem link da Amazon.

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
