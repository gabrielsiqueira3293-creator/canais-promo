---
name: promo-metricas
description: >-
  Vendas e resultado dos canais de promoção (pacote canal-promo): importa os relatórios CSV das lojas (Shopee,
  Amazon, Awin/KaBuM!, Mercado Livre, AliExpress, Terabyte), liga cada venda ao canal pelo subid, tira as
  canceladas, junta com posts e seguidores e gera o relatório semanal com comissão por canal, por post, por
  loja e por categoria, com leituras do que mudar. Use quando pedirem "quanto o canal vendeu", "relatório da
  semana", "importa o relatório da Shopee", "qual canal rende mais", "vale a pena manter o canal X", ou para
  decidir cota e nota mínima.
---

# Vendas e relatório

## 1. Importar os relatórios das lojas

Cada painel de afiliado exporta um relatório de conversões/pedidos em CSV. Baixe o do período e:
```bash
python3 promo/lib/promo.py vendas importar ~/Downloads/shopee-conversoes.csv --loja shopee
python3 promo/lib/promo.py vendas importar ~/Downloads/awin-transacoes.csv --loja kabum
python3 promo/lib/promo.py vendas importar ~/Downloads/amazon-pedidos.csv --loja amazon
```
- As colunas são reconhecidas pelo nome (data/hora do pedido, id do pedido, item, valor, comissão, status,
  sub_id/tag/etiqueta/clickref/ID de rastreamento). A saída mostra o que foi reconhecido: confira na primeira vez.
- O **canal** vem do subid: `lojas.json → subids` (ex.: o ID de rastreamento da Amazon de cada canal) ou o
  `subid` do canal. Venda "sem canal" = link sem subid (link manual, ou link salvo da API sem subid).
- Importar de novo o mesmo arquivo não duplica (pedido + produto são a chave).
- Vendas canceladas, recusadas ou devolvidas ficam fora da comissão.
- Mercado Livre: use uma etiqueta por canal no Gerador de link para o relatório separar por canal.

## 2. Seguidores

Toda semana, no mesmo dia: `promo.py seguidores <canal> <número>` (ver skill promo-crescimento).

## 3. Relatório

```bash
python3 promo/lib/promo.py relatorio --dias 7      # ou 30
```
Gera `promo/relatorios/AAAA-MM-DD-7d.md` com:
- comissão no período (sem canceladas);
- por canal: posts, vendas, comissão, **comissão por post**, seguidores e crescimento;
- vendas sem canal (problema de subid);
- lojas e categorias;
- leituras automáticas (canal que rende muito ou pouco por post, canal sem venda, canal perdendo seguidor).

Ao apresentar: comece pela comissão total e pelo canal que mais rende por post; depois o que mudar, em no máximo
3 ações concretas (ex.: "subir a cota do hardware de 4 para 6", "nota mínima do achadinhos de 45 para 55",
"criar ID de rastreamento da Amazon para o canal setup").

## 4. Como decidir

| métrica | leitura |
|---|---|
| comissão por post alta | o público compra: pode postar mais nesse canal |
| comissão por post baixa e seguidores caindo | menos posts, régua mais alta |
| muitas vendas de uma loja | priorize vigiados e buscas dessa loja |
| categoria que vende × categoria que só posta | ajuste `categorias` e vigiados |
| comissão pendente × aprovada | as lojas confirmam depois do prazo de devolução: olhe o mês fechado para decisões grandes |

Os números do relatório dependem dos CSVs importados: sem importar, não há venda. Diga isso quando o relatório
vier zerado.
