---
name: promo-setup
description: >-
  Configuração inicial dos canais de promoção no WhatsApp (pacote canal-promo): cria a pasta promo/, define os
  canais (vitrine "bug de preço" + canais de nicho de tecnologia), o nome, a descrição e a identidade de cada um,
  o passo a passo para criar os Canais no WhatsApp, as contas de afiliado de cada loja (Amazon, KaBuM! pela
  Awin, Terabyte, Mercado Livre, Shopee, AliExpress, Pichau, Magalu) com o modo de gerar link e o subid de cada
  canal, as chaves de API no .env, o Telegram e a liberação de rede. Use quando pedirem "configurar os canais",
  "começar o canal de promoção", "cadastrar afiliado", "pôr meu ID da Amazon", "criar mais um canal", "mudar o
  nome do canal", "liberar a Shopee/KaBuM", ou quando o promo.py disser que falta configuração.
---

# Configuração dos canais de promoção

Objetivo: em uma conversa, sair do zero para `promo.py verificar` sem pendências. Pergunte só o que mudaria a
configuração (nomes dos canais, contas de afiliado que já existem). O resto tem padrão bom.

## 1. Criar a pasta

```bash
bash canal-promo/instalar.sh .                  # se promo/lib ainda não existe no projeto
python3 promo/lib/promo.py iniciar              # cria promo/config, promo/.env e o banco
python3 promo/lib/promo.py verificar            # lista o que falta
```

## 2. Os canais (promo/config/canais.json)

O modelo já vem com 6 canais, pensados para tecnologia:

| id | papel | o que entra | cota inicial |
|---|---|---|---|
| `bug-de-preco` | **vitrine** (tipo principal): só o melhor de todos, nota ≥ 78 | tudo, menos acessório barato | 6/dia |
| `hardware` | nicho | placa de vídeo, processador, placa-mãe, RAM, SSD, fonte, gabinete, cooler | 4/dia |
| `setup` | nicho | monitor, teclado, mouse, headset, cadeira, mesa, LED, microfone, controle | 4/dia |
| `notebooks` | nicho | notebook, PC pronto, kit upgrade (acima de R$ 800) | 3/dia |
| `mobile` | nicho | celular, tablet, fone sem fio, smartwatch | 3/dia |
| `achadinhos` | nicho | até R$ 250: cabo, hub, suporte, LED, pendrive, mousepad | 4/dia |

Cada oferta vai para **um canal de nicho** e, se for muito forte, **também para a vitrine** (no máximo 2
canais, em rodadas diferentes). É a vitrine que leva seguidor para os canais menores.

Ajuste com a pessoa:
- **Nomes**: peça os nomes que ela quer. Se não tiver, proponha 3 opções por canal com as regras de
  `references/canais-whatsapp.md` (curto, diz o assunto, tem "oferta/promo/achado", sem marca de terceiros).
  **Nunca** use nome, logo ou cor de loja (KaBuM!, Pichau…) nem de outro canal conhecido.
- **Começar com menos canais** é válido: 2 ou 3 canais bem cuidados rendem mais que 6 parados. Desligue com
  `"ativo": false`.
- **Cota** (`rodadas`): comece baixo (o modelo) e suba quando o relatório mostrar venda por post boa.
- **Cores** (`cor`, `cor_destaque`): viram o cartão da oferta. Contraste alto (fundo escuro + destaque claro).
- **subid**: só letras e números, um por canal. É o que liga a venda ao canal no relatório da loja.
- **link**: o convite do canal (whatsapp.com/channel/…), depois de criar no WhatsApp.

Depois de editar: `python3 promo/lib/promo.py canais` mostra o resumo.

## 3. Criar os Canais no WhatsApp

Passo a passo, descrição e foto em `references/canais-whatsapp.md`. Pontos que não podem faltar:
1. Crie os canais no **número principal** (ele é o dono). Quando chegar o segundo número, ele entra como
   administrador (até 16 administradores por canal); assim, se um dia o chip do robô cair, nada se perde.
2. Descrição de cada canal: o que entra, a frequência e "**links de afiliado**" (exigência de transparência).
3. Copie o link de convite para `canais.json → link`.

## 4. Contas de afiliado (promo/config/lojas.json)

Detalhes de cada programa (onde se cadastrar, como o link é gerado, subid, cuidados) em `references/lojas.md`.
Resumo do que preencher:

| loja | modo | o que pôr |
|---|---|---|
| Amazon | `tag` | um ID de rastreamento por canal em `subids` (ex.: `seunome-hw-20`); só um ID? ponha o mesmo em `"_padrao"` |
| KaBuM! | `modelo` (Awin) | seu ID de publisher da Awin no lugar de `SEU_ID_AWIN`; confira o `awinmid` da KaBuM! no painel da Awin |
| Terabyte | `tag` | gere um link no painel de parceiro e copie o nome e o valor do parâmetro de parceiro |
| Mercado Livre | `manual` | nada aqui: cada link vem do Gerador de link do painel (`promo.py add <url> --link <link gerado>`) |
| Shopee | `api` | `SHOPEE_APP_ID` e `SHOPEE_SECRET` em `promo/.env` (Open API, depois da aprovação) |
| AliExpress | `api` | `ALIEXPRESS_APP_KEY`, `ALIEXPRESS_APP_SECRET` e um tracking_id por canal em `subids` |
| Pichau, Magalu | `manual` | ligue (`ativo: true`) quando tiver a conta; link colado à mão |

Loja sem conta: deixe `"ativo": false`. A curadoria aprova, mas a fila avisa "sem link de afiliado" e o post
não sai. **Post sem link de afiliado não sai nunca.**

`confianca` (0 a 10) pesa na nota: loja oficial e grande no alto, marketplace aberto no meio.

## 5. Chaves (promo/.env)

Só o que for usar. O arquivo já vem com os nomes. Nunca cole chave no chat: a pessoa edita o `.env` (ou, numa
sessão na nuvem, use a ferramenta de pedir credencial quando houver). O `.env` não vai para o git.

## 6. Telegram (recomendado, grátis e oficial)

1. No Telegram, fale com @BotFather → `/newbot` → guarde o token em `TELEGRAM_BOT_TOKEN`.
2. **Espelho**: crie um canal no Telegram para cada canal do WhatsApp (mesmo nome), ponha o bot como
   administrador com permissão de publicar e preencha `canais.json → telegram.chat_id` com `@nomedocanal`.
   `promo.py telegram espelho` publica sozinho, sem risco.
3. **Fila no celular**: mande `/start` para o bot, rode `promo.py telegram descobrir-chat`, ponha o número em
   `TELEGRAM_CHAT_FILA`. `promo.py telegram celular --rodada 18:00` manda os posts da rodada para o celular.

## 7. Rede (sessão na nuvem com rede limitada)

Os scripts precisam alcançar as lojas e as APIs. Hosts usados: `www.kabum.com.br`, `www.terabyteshop.com.br`,
`www.pichau.com.br`, `www.amazon.com.br`, `produto.mercadolivre.com.br`, `www.mercadolivre.com.br`,
`shopee.com.br`, `open-api.affiliate.shopee.com.br`, `api-sg.aliexpress.com`, `api.telegram.org`, `is.gd`
(encurtador, opcional) e os servidores de imagem das lojas (para o cartão). Proponha liberar só os das lojas
que a pessoa usa. No computador da pessoa nada disso é preciso.

## 8. Fechar

`python3 promo/lib/promo.py verificar` sem pendências das lojas ativas → siga para a skill promo-ofertas
(montar o histórico e a lista de vigiados) e rode o primeiro `promo.py dia`.
