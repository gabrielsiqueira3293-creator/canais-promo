# Regras e riscos dos canais de promoção

Não é aconselhamento jurídico. É a régua prática do pacote. Quando uma regra de loja mudar, a página oficial
do programa vale mais do que este arquivo.

## 1. Publicidade e consumidor

**Identificar que é publicidade.** O Guia de Publicidade por Influenciadores do CONAR pede que a relação
comercial fique clara para quem lê. Link de afiliado é relação comercial. Por isso todo post leva o aviso
(padrão: "_Link de afiliado: o preço é o mesmo pra você e o canal ganha uma comissão._") e a descrição de cada
canal diz que os links são de afiliado. Não tire o aviso para "ficar mais limpo".

**Não enganar sobre preço.** O Código de Defesa do Consumidor proíbe publicidade enganosa (art. 37). Na prática:
- preço riscado só se foi o preço praticado de verdade há pouco tempo (o pacote usa a mediana de 30 dias do
  nosso histórico, ou o preço normal conferido com a fonte anotada);
- "menor preço em N dias" só com N dias de histórico real;
- cupom, frete grátis e parcelamento só se valem para qualquer pessoa (cupom de primeira compra: diga que é de
  primeira compra);
- preço à vista no PIX ≠ preço parcelado: diga qual é qual;
- escassez ("últimas unidades", "acaba hoje") só se a loja mostra.

**Preço muda.** A loja muda o preço a qualquer hora. Por isso existe o `conferir` antes de cada rodada, e o
texto padrão não promete validade. Se alguém reclamar que o preço mudou, responda com educação e, se o post
ainda estiver no ar com preço errado, apague ou corrija.

## 2. WhatsApp

- **Canais** são para transmissão: só administradores postam e seguidores reagem. Não existe API oficial da
  Meta para postar em Canais. O modo semi (pessoa postando) não fere regra nenhuma.
- **Automação não oficial** (Evolution API, Baileys, WhatsApp Web automatizado) vai contra os termos do WhatsApp.
  O número pode ser banido. Use só com o segundo número, como administrador, nunca como dono do canal (skill
  promo-automatico).
- **Diretrizes dos Canais**: nada de conteúdo enganoso, golpe, produto proibido, spam. Canal denunciado pode ser
  suspenso. Não poste ofertas de loja duvidosa (vendedor sem reputação, preço impossível): além de perder
  seguidor, é o tipo de coisa que gera denúncia.
- **Grupos e listas de transmissão** têm regras próprias; mandar link para quem não pediu é spam.

## 3. Programas de afiliados (confira o termo atual de cada um)

| loja | pontos de atenção |
|---|---|
| Amazon Associados | Leia o Contrato Operacional e as Políticas do Programa antes de postar: há regras sobre onde o link pode aparecer (o contrato fala de e-mail, conteúdo offline e mensagens privadas) e sobre exibir preço (preço tirado da API ou com data/hora). Se o termo atual não deixar claro que canal de mensageiro é permitido, pergunte ao suporte do programa antes de escalar. Crie um ID de rastreamento por canal. |
| KaBuM! (Awin) | Inscrição pela Awin, com aprovação. Confira na página do anunciante os tipos de mídia aceitos (cupom, mensageiro, redes sociais) e a validade do cookie. |
| Terabyte | O regulamento do Programa de Parceiros exige link oficial com o parâmetro de parceiro e diz que link em anúncio pago (Google Ads, Facebook Ads…) não gera comissão. Não encurte sem confirmar que vale. |
| Mercado Livre | Link do Gerador de link do painel (mercadolivre.com/sec/…). Não há API pública de link: não monte link "na mão" com parâmetros sem confirmar que o programa aceita. |
| Shopee | Open API oficial (link curto com subId). Respeite o limite de chamadas. |
| AliExpress | Portals: produto importado tem prazo longo e taxa de importação; diga isso no post quando for relevante. |

Regras gerais: nada de comprar pelo próprio link para gerar comissão; nada de cupom de outro afiliado; nada de
"clique para ajudar o canal" sem oferta real.

## 4. Dados e chaves

- `promo/.env` guarda as chaves e nunca vai para o git (o `iniciar` cria o `.gitignore`).
- Não poste nem mande para fora os relatórios de venda (têm dados de pedido).
- Seguidores de Canal são anônimos para os administradores: não tente coletar número de quem segue.
