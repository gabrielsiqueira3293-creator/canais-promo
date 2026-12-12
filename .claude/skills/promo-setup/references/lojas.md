# Programas de afiliados para tecnologia (Brasil)

Comissão, cookie e regras mudam: os números finais estão sempre no painel de cada programa. Este arquivo diz
como cada um funciona com o pacote. Onde a informação não foi confirmada, está escrito "confirme".

## Como o pacote gera o link (lojas.json → modo)

| modo | como funciona | lojas |
|---|---|---|
| `tag` | pega o link limpo do produto e acrescenta os parâmetros (`parametros`), com `{subid}` trocado pelo código do canal | Amazon, Terabyte |
| `modelo` | monta o link a partir de um modelo com `{url_codificada}` e `{subid}` | KaBuM! (deeplink da Awin) |
| `api` | pede o link curto à API oficial da loja, com o subid do canal | Shopee, AliExpress |
| `manual` | a pessoa gera o link no painel da loja e cola (`promo.py add <url> --link <link>` ou coluna `link_afiliado` na planilha) | Mercado Livre, Pichau, Magalu, qualquer outra |

`{subid}` = `lojas.json → <loja> → subids → <canal>`; se não houver, `"_padrao"`; se não houver, o `subid` do
canal em `canais.json`. Teste qualquer link com: `python3 promo/lib/links.py <url-do-produto> --canal hardware`.

## Amazon Associados

- **Cadastro**: associados.amazon.com.br. A conta fica provisória até as primeiras vendas qualificadas no prazo
  do programa (confira no painel).
- **Link**: `https://www.amazon.com.br/dp/<ASIN>?tag=<seu-id>-20`. O pacote limpa o link (tira `ref=`, `keywords`,
  outra `tag`) e põe a sua.
- **Um ID por canal**: no painel, "Gerenciar IDs de rastreamento" → crie um por canal (ex.: `nomehw-20`,
  `nomesetup-20`). Ponha em `subids`. O relatório da Amazon vem separado por ID: é assim que se sabe qual canal
  vendeu.
- **API de produtos**: a PA-API 5 foi substituída pela Creators API em 2026 (OAuth, exige conta aprovada e
  volume mínimo de vendas). O pacote não depende dela: lê a página ou recebe o preço digitado. Quando a conta
  tiver acesso à Creators API, dá para acrescentar uma fonte nova.
- **Atenção às regras** (veja `regras-e-riscos.md` da skill promo): onde o link pode aparecer e como mostrar
  preço. Confira o Contrato Operacional atual antes de escalar.

## KaBuM! (pela Awin)

- **Cadastro**: o programa de afiliados da KaBuM! roda na Awin (kabum.com.br/hotsite/afiliados). Crie a conta de
  publisher na Awin e peça para entrar no programa da KaBuM!; há aprovação.
- **Link (deeplink da Awin)**:
  `https://www.awin1.com/cread.php?awinmid=<id do anunciante>&awinaffid=<seu id de publisher>&clickref=<subid>&ued=<link do produto codificado>`
  O modelo já vem com `awinmid=17729` (perfil da KaBuM! na Awin): **confirme no painel da Awin** (Anunciantes →
  KaBuM! → Ferramentas de link) e troque `SEU_ID_AWIN` pelo seu ID.
- **subid**: `clickref` aparece no relatório de transações da Awin.
- Cookie e comissão por categoria: no perfil do anunciante na Awin (eletrônicos costumam ter percentual baixo).
- **Link longo**: o deeplink é grande. Para encurtar, ligue `"encurtar": true` (usa o is.gd, ou o Bitly com
  `BITLY_TOKEN`), depois de conferir nos termos do programa se link encurtado é aceito.

## Terabyte

- **Cadastro**: ser cliente cadastrado em terabyteshop.com.br e pedir a entrada no Programa de Parceiros
  (regulamento em terabyteshop.com.br/site/regras-programa-de-parceiros).
- **Link**: link oficial do produto com o parâmetro de parceiro. Gere um link no painel e copie o nome e o valor
  do parâmetro para `parametros` (ex.: `{"<nome>": "<seu código>"}`). Confirme se o painel aceita um código por
  canal; se aceitar, use `{subid}` no valor e os códigos em `subids`.
- **Regras**: link sem o parâmetro não gera comissão; link em anúncio pago não gera comissão. Também aparece em
  redes de afiliados (ex.: Lomadee): use um só caminho.

## Pichau

- Confirme se há programa de afiliados ativo e por qual caminho (próprio ou rede). Até lá, `ativo: false`.
- Quando tiver: modo `manual` (link colado) ou `tag` (se o link for o do produto com um parâmetro).
- A página da Pichau costuma publicar dados do produto que o leitor automático entende; se bloquear, use
  `promo.py add` com o preço.

## Mercado Livre

- **Cadastro**: Programa de Afiliados e Criadores (mercadolivre.com.br/l/afiliados-home).
- **Link**: painel → Ferramentas → Gerador de link. Sai `mercadolivre.com/sec/…`. Não há API pública oficial
  para gerar link de afiliado: o pacote trabalha em modo `manual` (a pessoa cola o link gerado).
- **Etiquetas**: o painel permite organizar links por etiqueta. Use uma etiqueta por canal e o relatório separa
  por canal.
- Muitos vendedores diferentes: prefira loja oficial, MercadoLíder e Full (entrega rápida). Na dúvida, não poste.

## Shopee

- **Cadastro**: affiliate.shopee.com.br. Depois da aprovação, o painel mostra a área de Open API com App ID e
  Secret.
- **API**: GraphQL em `open-api.affiliate.shopee.com.br/graphql`, assinatura SHA256 (o pacote cuida). Consultas:
  `productOfferV2` (busca ofertas com comissão e desconto) e `generateShortLink` (link curto com `subIds`).
- **subid**: só letras e números. O relatório de conversões traz a coluna de sub_id.
- **Cuidado com qualidade**: muito vendedor pequeno e desconto inflado. A nota já desconta (`confianca: 5`);
  prefira loja oficial (a API marca) e produto com muita venda e boa avaliação.

## AliExpress (Portals)

- **Cadastro**: portals.aliexpress.com e uma conta no Open Platform com app de afiliado (App Key/Secret).
- **API**: `aliexpress.affiliate.product.query` (ofertas em reais, entrega no Brasil) e
  `aliexpress.affiliate.link.generate` (link com tracking_id). O pacote assina com HMAC-SHA256; se a API recusar
  a assinatura, confira a documentação do Open Platform (o método de assinatura varia entre versões).
- **Um tracking_id por canal**: crie no portal e ponha em `subids`.
- No post: produto importado tem prazo de entrega maior e pode ter imposto de importação. Diga isso quando fizer
  diferença (o gancho é um bom lugar).

## Magalu (Parceiro Magalu)

- Vitrine própria no Magazine Você, com link gerado no app/painel do Parceiro. Modo `manual`.

## Outras lojas

Qualquer loja com programa (Casas Bahia, Fast Shop, Samsung, Dell…) entra em `lojas.json` com o nome que o
`links.py` reconhece (`python3 promo/lib/links.py <url>` mostra) e modo `manual`, `tag` ou `modelo`.
