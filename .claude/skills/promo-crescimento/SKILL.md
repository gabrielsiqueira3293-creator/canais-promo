---
name: promo-crescimento
description: >-
  Crescimento dos canais de promoção no WhatsApp (pacote canal-promo): plano de 0 a 1.000 e de 1.000 a 10.000
  seguidores, divulgação cruzada entre a vitrine e os canais de nicho, status do WhatsApp, Instagram/TikTok/Reels
  com as ofertas, link na bio, Telegram como segundo canal, frequência, reações e enquetes, Black Friday, e o
  acompanhamento de seguidores por canal. Use quando pedirem "como crescer o canal", "ganhar seguidores",
  "divulgar o canal", "o canal não cresce", "estratégia de lançamento", "conteúdo pro Instagram do canal", ou
  ao anotar seguidores.
---

# Crescer os canais

Canal de promoção cresce por **indicação** (a pessoa manda a oferta para um amigo, que entra no canal) e por
**vitrine** (o canal principal leva aos de nicho). Oferta boa é o motor; o resto é dar caminho até o canal.

## 1. Medir antes de mexer

Uma vez por semana, no mesmo dia, anote os seguidores de cada canal (aparece nas informações do canal):
```bash
python3 promo/lib/promo.py seguidores bug-de-preco 1532
python3 promo/lib/promo.py relatorio --dias 7        # crescimento por canal junto com vendas
```
Mudou alguma coisa (frequência, nome, divulgação)? Mude uma por vez e compare semana com semana.

## 2. Plano por fase

Detalhes, roteiros e moldes em `references/crescimento.md`.

| fase | foco | ações principais |
|---|---|---|
| 0 → 100 | provar que o canal presta | primeiros 7 dias só com ofertas fortes (nota alta, preço normal conferido); convidar quem já conhece; status do WhatsApp com as melhores ofertas; mensagem fixada |
| 100 → 1.000 | dar caminho até o canal | vitrine divulgando os nichos (assinatura + post semanal "nossos canais"); Reels/TikTok curtos com a oferta do dia; link na bio; grupos de que vocês já participam (sem spam: só quando a oferta for do assunto do grupo e o grupo permitir) |
| 1.000 → 10.000 | constância e datas fortes | 4 rodadas fixas todo dia; conteúdo de "vale a pena?" e kits; Black Friday com histórico como diferencial ("aqui não tem Black Fraude"); parceria de divulgação cruzada com canais de assunto vizinho (não concorrente) |

## 3. Regras que não mudam

- **Frequência fixa > volume**. Seguidor sai de canal que manda 30 ofertas mornas por dia. Comece com 3 a 6
  posts por canal e suba só quando o relatório mostrar que não perde seguidor.
- **Horários fixos** (9h, 12h30, 18h, 21h no modelo): a pessoa aprende quando olhar.
- **Uma oferta ruim custa mais que dez boas rendem.** Na dúvida, não poste.
- **Reações** são o termômetro: oferta com poucas reações = categoria ou preço que o público não quer.
- **Enquetes** (recurso nativo) a cada 1 ou 2 semanas: o resultado vira vigiados novos.
- Nunca compre seguidor nem use automação para "seguir em massa": canal pode ser suspenso.

## 4. Conteúdo fora do WhatsApp (o que mais traz seguidor)

- **Reels/TikTok/Shorts de 7 a 15 s**: a oferta do dia (produto, preço normal × preço de hoje, "link no canal").
  Use as skills de vídeo do banco (ex.: `lamina-remotion` para lâmina animada, `gancho-video` para os 3 primeiros
  segundos) com o cartão da oferta como base.
- **Status do WhatsApp** do número principal: 1 a 3 ofertas fortes por dia com o link do canal.
- **Link na bio** (Instagram/TikTok): uma página simples com os canais (pode ser um artifact ou o próprio link
  da vitrine).
- **Telegram**: espelho automático dos canais (skill promo-setup → Telegram); quem prefere Telegram também segue.

## 5. Sinais de alerta

| sinal | o que fazer |
|---|---|
| perdeu seguidores na semana | menos posts, nota mínima mais alta, rever horários |
| muitas visualizações e poucas vendas | ofertas sem apelo para o público (veja categorias no relatório) ou link quebrado |
| um canal de nicho parado em < 200 por semanas | juntar com outro nicho (menos canais, mais fortes) |
| denúncia/aviso do WhatsApp | revisar as regras (skill promo → regras-e-riscos) e parar qualquer automação |
