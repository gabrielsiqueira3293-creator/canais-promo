---
name: promo-ofertas
description: >-
  Acha ofertas de tecnologia para os canais de promoção (pacote canal-promo) e monta o histórico de preço que
  separa promoção real de falsa: lista de produtos vigiados (placa de vídeo, processador, SSD, monitor,
  periféricos… relidos todo dia na KaBuM!, Terabyte, Pichau, Amazon), buscas automáticas nas APIs da Shopee e
  do AliExpress, link avulso, planilha CSV, preço normal conferido para começar sem histórico e calendário de
  datas fortes do varejo. Use quando pedirem "acha ofertas", "procura promoção de X", "vigia esse produto",
  "importa essa planilha", "tem oferta de placa de vídeo?", "monta a lista de produtos", "Black Friday", ou
  quando a fila ficar com vaga sobrando.
---

# Achar ofertas e montar o histórico

Uma oferta só é boa comparada com o preço normal. Este passo junta as duas coisas: **ofertas candidatas** e
**histórico de preço**. Toda entrada passa por `coleta.registrar()`, que classifica a categoria, grava o preço e
abre uma oferta "nova" para a curadoria.

## 1. As 7 portas de entrada

| porta | quando usar | comando |
|---|---|---|
| **Varredura KaBuM!** | categorias inteiras e as páginas de promoção da KaBuM! (100 produtos por leitura, preço no PIX e no cartão, parcelas, foto, oferta relâmpago). Todo preço vai para o histórico; só vira oferta o que caiu desde a leitura anterior. Listas em `fontes.json → "kabum"`; parceiros do marketplace ficam fora por padrão | `promo.py coletar --so listas` |
| **Radar do Telegram** | canais PÚBLICOS de promoção no Telegram (`t.me/s/<canal>`) como dica. Do post só entram o link e o preço anunciado; o produto é lido na loja (KaBuM!/Terabyte/Pichau pela página, Mercado Livre pelo perfil social do link curto: preço conferido) e vai para a curadoria com o NOSSO texto e o NOSSO link. Amazon e Shopee entram com o preço anunciado, marcadas "NÃO conferido" (conferir no celular antes de postar). Pula cupom, convite, post sem preço, loja desligada e o que está fora do nicho; lembra o último post lido de cada canal (`promo/dados/radar.json`). Canais e lojas em `fontes.json → "radar"` | `promo.py coletar --so radar` |
| **Vigiados** | produtos-chave do nicho em lojas sem API (KaBuM!, Terabyte, Pichau, Amazon). Relidos todo dia: viram histórico e disparam oferta quando caem | `promo.py vigiar <url> [--alvo 1500]` e `promo.py coletar --so vigiados` |
| **APIs** | Shopee e AliExpress: buscas por palavra-chave em `promo/config/fontes.json` | `promo.py coletar --so apis` |
| **Link avulso** | a pessoa (ou o Claude, pesquisando) achou uma oferta | `promo.py add <url> [--preco --cupom --link --frete --parcelas]` |
| **Planilha** | lista grande de uma vez (exportada de painel de afiliado, ou montada à mão) | `promo.py importar ofertas.csv` |
| **Pesquisa do Claude** | faltou oferta para algum canal | pesquise (abaixo) e entre por `add` |

`promo.py dia` já roda APIs + varredura + radar + vigiados (o que a varredura acabou de ler não é relido de novo).

Radar, regras de convivência: nunca copiar o texto nem a imagem do outro canal (o post é nosso, a foto é a da
loja); nunca ler grupo de WhatsApp com robô; nunca passar por bloqueio de site. O radar se identifica como
`canal-promo-radar/1.0`. Para testar um canal novo: `python3 promo/lib/fontes/radar.py <canal> 24` (só mostra as
dicas). O cupom citado pelo outro canal NÃO vai para o post (pode ser cupom pessoal dele; fica em
`extra.radar.cupom_do_canal`; `levar_cupom: true` muda isso). Na curadoria, oferta do radar sem histórico nosso vale
45 pontos com preço conferido e 20 sem
(`regras.json → radar_pontos_conferido / radar_pontos_sem_conferir`).
Para achar o caminho de uma categoria nova da KaBuM!: abra a categoria no site e copie o caminho do endereço
(ex.: `/perifericos/headset-gamer`); teste com `python3 promo/lib/fontes/kabum.py <caminho>`.

### Planilha
Colunas reconhecidas (nomes em português ou inglês; separador `,` ou `;`; vírgula decimal aceita): `url`
(obrigatória), `titulo`, `preco`, `preco_de`, `preco_pix`, `preco_normal`, `preco_normal_fonte`, `parcelas`,
`cupom`, `link_afiliado`, `imagem`, `loja`, `categoria`, `frete_gratis`, `comissao`, `vigiar`, `preco_alvo`.
Linha sem título ou sem preço: o script tenta ler a página. Exemplo pronto em `canal-promo/exemplos/ofertas-exemplo.csv`.

### Página que não abre
Loja com anti-robô ou rede bloqueada: o `add` avisa. Entre com o preço visto na página
(`--titulo "…" --preco 1899,90 --pix 1799,90 --parcelas "10x de R$ 189,99 sem juros"`). **Nunca chute preço.**
Link encurtado (amzn.to, s.shopee…): abra e use o link completo do produto.

## 2. Montar a lista de vigiados (primeiro dia)

A lista de vigiados é o coração do canal de hardware/setup. Use `references/radar-tech.md`: produtos que mais
vendem e mais caem de preço em cada categoria. Para cada canal ativo:
1. Escolha 10 a 30 modelos do radar (o que o público do canal compra).
2. Ache a página do produto nas lojas com conta de afiliado (mesmo modelo em 2 ou 3 lojas = mais chance de
   pegar a queda). Prefira a página oficial do produto, não busca nem anúncio.
3. `promo.py vigiar <url> --alvo <preço que seria "bug">` para cada um. O alvo: uns 15% abaixo do preço normal
   atual. Bateu o alvo, a nota ganha +25.
4. `promo.py vigiados` mostra a lista com o menor preço de 90 dias e o alvo.

Revise a lista uma vez por mês: troque modelo que saiu de linha, acrescente lançamento que ficou popular.

## 3. Começo sem histórico (as primeiras semanas)

Sem pelo menos 7 dias de histórico próprio, a curadoria não deixa usar preço riscado nem o selo "menor preço",
e a nota fica baixa. Para o canal não começar vazio:
1. Para cada oferta candidata forte, **confira o preço normal** num site de histórico de preços (comparadores
   que mostram o gráfico de 30/90 dias) ou no gráfico de preço da própria loja.
2. Entre com `--normal <preço normal> --normal-fonte "<site>, gráfico de 90 dias"` (ou as colunas
   `preco_normal` e `preco_normal_fonte` na planilha).
3. A curadoria usa esse preço como referência (até 40 pontos), põe ele como preço riscado e mostra a fonte no
   motivo. Sem fonte, não use: o riscado tem que ser verdade.
4. Em paralelo, os vigiados vão formando o histórico; depois de 30 dias o preço conferido quase não é mais
   preciso.

## 4. Pesquisa do Claude (quando falta oferta)

Quando um canal ficou com vaga e as fontes não trouxeram nada bom:
- Procure nas páginas de oferta das lojas com conta (ofertas do dia, relâmpago, cupons da semana), com a
  ferramenta de navegação ou de busca disponível.
- Confira 3 coisas antes de entrar: preço normal (histórico), vendedor (loja oficial ou vendedor bem avaliado) e
  se o cupom vale para todo mundo.
- Entre com `add`, rode `curar` e `fila`. Se mesmo assim não passar na nota, **deixe a vaga vazia**.

## 5. Calendário

Datas em que o volume de oferta (e de venda) dispara estão em `references/radar-tech.md` → "Datas fortes".
Uma semana antes: suba a cota dos canais, reforce a lista de vigiados da categoria do evento e combine com a
skill promo-crescimento (post de "aquecimento").

## 6. Fontes automáticas (fontes.json)

```json
"shopee": {"ativo": true, "ordem": "vendas", "limite": 20, "preco_minimo": 30, "comissao_minima": 3,
           "buscas": [{"palavra": "mouse gamer", "categoria": "mouse"}, ...]}
```
- `ordem`: vendas (mais vendidos), comissao, preco, relevancia.
- `categoria` fixa evita erro do classificador em título confuso.
- Comece com 10 buscas por loja e veja no `curar` quais trazem oferta aprovada; troque as que só trazem lixo.
- Teste uma busca isolada: `python3 promo/lib/fontes/shopee.py buscar "ssd nvme 1tb"`.
