---
name: promo-curadoria
description: >-
  Curadoria das ofertas dos canais de promoção (pacote canal-promo): dá nota de 0 a 100 pelo histórico real de
  preço (mediana de 30 dias, menor de 90, preço-alvo, preço normal conferido), descarta promoção falsa ("de"
  inflado, preço acima do normal), escolhe o canal de nicho e a vitrine para cada oferta, evita repetir o mesmo
  produto e permite aprovar ou descartar à mão. Use quando pedirem "avalia essas ofertas", "por que essa não
  entrou?", "essa promoção é verdadeira?", "aprova essa pro canal X", "tá postando pouco/muito", "muda a nota
  mínima", ou depois de coletar ofertas.
---

# Curadoria: nota, canal e descarte

```bash
python3 promo/lib/promo.py curar            # avalia as ofertas novas
python3 promo/lib/promo.py curar --todas    # reavalia também as aprovadas (depois de mudar regras/canais)
python3 promo/lib/promo.py ofertas --status aprovada
```

## 1. Como a nota é feita

Toda a conta está no topo de `promo/lib/curadoria.py`. Em resumo:

| peso | de onde vem |
|---|---|
| até 40 | quanto o preço está abaixo da **mediana de 30 dias do nosso histórico** (20% abaixo = nota cheia) |
| +20 / +10 | menor preço da janela longa (90 dias) / menor dos últimos 30 dias |
| −15 | preço acima do normal (a "promoção" é mentira) |
| até 40 | sem histórico, mas com **preço normal conferido** com fonte (conta como a mediana, sem bônus de menor preço) |
| 45 / 20 | sem histórico, mas apontada pelo **radar do Telegram**: 45 com o preço conferido na loja, 20 sem conferir (Amazon/Shopee: sai com o alerta "NÃO conferido", abrir a loja antes de postar) |
| até 25 | sem histórico nem preço conferido: desconto anunciado pela loja, com peso menor |
| +25 | bateu o preço-alvo de um vigiado |
| +5, +3 | cupom; frete grátis |
| até 7 | confiança da loja (`lojas.json → confianca`) |
| até 10 | procura da categoria (placa de vídeo, SSD, celular no alto; acessório no baixo) |
| até 5, +3 | comissão; produto muito vendido (dado da API) |

O resultado traz **motivos** (+) e **alertas** (!). Leia os alertas antes de aprovar qualquer coisa à mão:
- "o 'de' da loja é maior que qualquer preço visto em 90 dias" → o desconto anunciado é falso; o post sai sem
  esse "de" (o riscado, se houver, é a mediana real).
- "preço X% ACIMA do normal" → não poste.
- "sem histórico suficiente" → só passa com preço normal conferido ou desconto anunciado muito alto e loja confiável.

## 2. Para qual canal vai

1. Canais que aceitam a categoria (`categorias`, ou `grupos`, ou `*`), a loja e a faixa de preço.
2. Nota ≥ `nota_minima` do canal (vitrine 78, nichos 55, achadinhos 45 no modelo).
3. Um canal de nicho (o mais específico) + a vitrine, se passar; no máximo `max_canais_por_oferta` (2).
4. Não repete o produto no mesmo canal dentro de `dias_sem_repetir_no_canal` (3), a não ser que o preço tenha
   caído mais `queda_extra_para_repetir` (5%) desde o último post.

Oferta aprovada vale `validade_oferta_horas` (12 h); depois expira e precisa ser coletada de novo.

## 3. Curadoria à mão (o olho humano/Claude)

Antes de montar a fila, olhe a lista aprovada e pergunte para cada oferta de nota alta:
- O produto é o que o título diz? (modelo, capacidade, versão: "RTX 4060" × "RTX 4060 Ti", "8 GB" × "16 GB")
- O vendedor é confiável? (marketplace: loja oficial ou bem avaliada)
- O cupom vale para todo mundo?
- É produto que o público do canal quer? (placa de vídeo de 3 gerações atrás em promoção não é notícia)

Ações:
```bash
python3 promo/lib/promo.py descartar 41 42              # tira (e retira da fila, se já estiver)
python3 promo/lib/promo.py aprovar 57 --canal setup     # força para um canal (nota baixa, mas você conferiu)
```
Ao aprovar à mão, diga o motivo para a pessoa ("conferi o preço normal no histórico do site X"). Prefira entrar
de novo com `--normal/--normal-fonte` em vez de aprovar à mão: assim a nota e o riscado ficam certos.

## 4. Ajustar as regras (promo/config/regras.json e canais.json)

| sintoma | ajuste |
|---|---|
| canal vazio, ofertas boas sendo descartadas | conferir se faltam vigiados/preço normal antes de baixar a nota; baixar `nota_minima` do canal em 5 de cada vez |
| canal cheio de oferta morna, seguidores saindo | subir `nota_minima` (5 por vez) e baixar a cota (`rodadas`) |
| mesma oferta aparecendo demais | subir `dias_sem_repetir_no_canal` |
| vitrine repetindo os nichos | subir a nota da vitrine (82–85) |
| oferta expira antes de postar | subir `validade_oferta_horas` (cuidado: preço velho) |

Depois de mudar: `promo.py curar --todas` e `promo.py fila --refazer`.
