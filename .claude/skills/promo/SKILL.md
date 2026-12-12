---
name: promo
description: >-
  Comando único dos CANAIS DE PROMOÇÃO NO WHATSAPP com links de afiliado (nicho de tecnologia: hardware,
  setup, notebook, celular, achadinhos), no modo SEMIAUTOMÁTICO: acha as ofertas (Shopee e AliExpress pela API,
  KaBuM!/Terabyte/Pichau/Amazon/Mercado Livre pela página ou pela planilha), guarda o histórico de preço, dá nota
  e descarta promoção falsa, escolhe o canal certo para cada oferta, escreve o post no formato do WhatsApp com
  o link de afiliado e o subid do canal, gera o cartão da oferta e monta o painel do dia (copiar imagem →
  copiar texto → postar). Também espelha no Telegram, importa os relatórios de venda e diz quanto cada canal
  rende. Use SEMPRE que pedirem "roda as promoções", "monta a fila de hoje", "posts de hoje", "achar ofertas",
  "rodada das 18h", "canal de ofertas", "canal de promoção", "link de afiliado", "achadinhos", "bug de preço",
  "postar no canal", "quanto o canal vendeu", ou falarem dos canais do WhatsApp de recomendação. As outras
  skills promo-* são etapas chamadas por esta.
---

# Canais de promoção · orquestrador

Vários canais de WhatsApp de tecnologia, um motor só. O Claude e os scripts fazem o trabalho pesado (achar,
conferir, dar nota, escrever, montar o painel) e uma pessoa posta, no modo **semiautomático**: uns 20 a 30
segundos por post, em 4 rodadas por dia. Quando chegar o segundo número, a skill `promo-automatico` liga o envio
automático sem mudar o resto.

Tudo mora em `promo/` no projeto: `config/` (canais, lojas, regras), `.env` (chaves, fora do git),
`dados/promo.db` (histórico), `fila/AAAA-MM-DD/` (painel do dia) e `relatorios/`. Os scripts ficam em
`promo/lib/`. Se `promo/lib/` não existir, instale: `bash canal-promo/instalar.sh <pasta do projeto>`.

## Regra de ouro: confiança acima de comissão

Canal de promoção vive de uma coisa: quem segue acredita que a oferta é boa. Um "de R$ 3.000 por R$ 2.500"
falso derruba isso. Por isso:

| Sempre | Nunca |
|---|---|
| Preço riscado = preço praticado de verdade (mediana do NOSSO histórico de 30 dias, ou preço normal conferido com fonte) | Usar o "de" da loja sem conferir |
| "Menor preço em N dias" com N = os dias que temos de histórico de fato | "Menor preço da história" sem prova |
| Aviso de link de afiliado em todo post | Esconder que é link de afiliado |
| Conferir o preço antes de cada rodada (`conferir`) | Postar oferta que já acabou |
| Postar menos e melhor | Encher o canal (perde seguidor) |
| Escassez só quando a loja mostra ("últimas unidades" visível na página) | "Só hoje", "corre" sem motivo |

As regras completas (CONAR, Código de Defesa do Consumidor, termos do WhatsApp e regras de cada programa)
estão em `references/regras-e-riscos.md`. Leia antes de mexer no texto padrão.

## 1. Primeira vez

1. Rode `python3 promo/lib/promo.py status`. Se der erro de pasta, é a primeira vez: siga a skill **promo-setup**
   (cria a pasta, os canais no WhatsApp, as contas de afiliado, as chaves e confere com `verificar`).
2. Sem histórico de preço, a curadoria é rígida de propósito. Nas primeiras semanas, use o **preço normal
   conferido** (skill promo-ofertas, seção "Começo sem histórico") e ponha os produtos-chave na lista de vigiados
   logo no primeiro dia: é o histórico que libera o preço riscado e o selo "menor preço".

## 2. A rotina do dia (o que fazer quando pedirem "roda as promoções")

```bash
python3 promo/lib/promo.py dia                 # coletar → curar → fila → painel
python3 promo/lib/promo.py ganchos exportar    # o Claude escreve título curto e gancho de cada post…
python3 promo/lib/promo.py ganchos aplicar     # …e aplica (refaz textos e cartões)
```
Depois:
1. Leia a saída da curadoria e da fila. Explique em poucas linhas: quantas ofertas entraram, o que foi aprovado
   (com o porquê), o que foi descartado por suspeita, e quais canais ficaram com vaga sobrando.
2. Canal com vaga sobrando = faltou oferta boa. **Não baixe a régua para encher.** Procure mais ofertas (skill
   promo-ofertas) ou deixe a vaga vazia.
3. Escreva os ganchos seguindo a skill **promo-posts** (uma linha, benefício concreto, sem exagero).
4. Entregue o painel: `promo/fila/AAAA-MM-DD/painel.html`. Com a ferramenta de enviar arquivo, mande o
   painel; diga o caminho completo.
5. Antes de cada rodada (ou quando pedirem "confere a rodada das 18h"): `promo.py conferir --rodada 18:00`.
6. Quando a pessoa disser o que postou (ou colar o comando do rodapé do painel): `promo.py postado …`.

Pedidos avulsos:
| pedido | o que fazer |
|---|---|
| "posta essa oferta: <link>" | `promo.py add <link>` (com `--preco/--cupom/--link` se a página não abrir), `curar`, `fila` |
| "vigia esse produto" | `promo.py vigiar <link> --alvo <preço>` |
| "acha ofertas de monitor" | skill promo-ofertas (APIs, vigiados, pesquisa) |
| "manda pro Telegram" | `promo.py telegram espelho` (canais do Telegram) ou `celular` (fila no celular) |
| "quanto vendeu?" | skill promo-metricas |
| "como cresço o canal?" | skill promo-crescimento |
| "quero automatizar de vez" | skill promo-automatico (segundo número) |

## 3. Etapas e skills

| etapa | skill | comando principal |
|---|---|---|
| configurar canais, lojas e chaves | `promo-setup` | `iniciar`, `verificar`, `canais` |
| achar ofertas e montar histórico | `promo-ofertas` | `add`, `importar`, `vigiar`, `coletar` |
| nota, descarte e canal certo | `promo-curadoria` | `curar`, `ofertas`, `aprovar`, `descartar` |
| texto e gancho dos posts | `promo-posts` | `ganchos`, `reescrever` |
| painel, rodadas e conferência | `promo-fila` | `fila`, `conferir`, `postado`, `telegram` |
| crescer os canais | `promo-crescimento` | `seguidores` |
| vendas e relatório | `promo-metricas` | `vendas importar`, `relatorio` |
| envio automático (fase 2) | `promo-automatico` | `whatsapp teste`, `whatsapp enviar` |

## 4. Agendar (opcional)

Se a pessoa quiser que a fila fique pronta sozinha todo dia, ofereça uma tarefa agendada que rode
`promo.py dia` de manhã e mande o painel. O agendamento roda numa sessão nova: ela precisa do repositório com a
pasta `promo/` (dados versionados à parte ou guardados fora) e da rede liberada para as lojas. Diga isso antes
de criar.

## 5. O que continua manual (diga, não finja)
- **Postar no WhatsApp** no modo semi: a pessoa posta pelo painel. Não existe API oficial da Meta para Canais.
- **Gerar link no painel** das lojas sem API de link (Mercado Livre, Pichau, Magalu): a pessoa cola o link.
- **Contar seguidores**: o número aparece no canal; anote com `promo.py seguidores`.
- **Baixar os relatórios de venda** nos painéis das lojas.

## 6. Acesso à rede
Os scripts leem páginas e APIs das lojas. Numa sessão na nuvem com rede limitada, as lojas precisam estar
liberadas (lista na skill promo-setup). Erro "Host not in allowlist" ou 403 do proxy = a rede bloqueou: peça
para liberar ou use `promo.py add` com o preço digitado. Nunca invente preço: escreva "não verificado".
