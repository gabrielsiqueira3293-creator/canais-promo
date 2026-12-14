---
name: promo-fila
description: >-
  O dia de postar nos canais de promoção (pacote canal-promo, modo semiautomático): monta a fila do dia nas
  rodadas de cada canal (9h, 12h30, 18h, 21h), gera os cartões das ofertas e o painel HTML (copiar imagem,
  copiar texto, abrir canal, marcar postado), confere os preços antes de cada rodada, registra o que foi ao ar,
  manda a fila para o celular pelo Telegram e espelha nos canais do Telegram. Use quando pedirem "monta a fila",
  "abre o painel", "confere a rodada das 18h", "postei esses", "pula esse", "manda a rodada pro meu celular",
  "posta no Telegram", "a oferta acabou", ou para organizar o dia de postagem.
---

# Fila, painel e rodadas

## 1. Montar a fila

```bash
python3 promo/lib/promo.py fila                 # do dia (usa as ofertas aprovadas e válidas)
python3 promo/lib/promo.py fila --refazer       # apaga a fila não postada e monta de novo
```
- **Rodada** = horário em que se posta em todos os canais de uma vez. Cada canal diz quantos posts quer em cada
  rodada (`canais.json → rodadas`).
- A melhor oferta do canal vai para a rodada de maior cota (empate: a mais tarde, quando há mais gente online).
- Canais de nicho escolhem primeiro; a vitrine repete a oferta em **outra** rodada (nunca o mesmo produto em dois
  canais na mesma rodada).
- A saída mostra a fila por rodada e os **canais com vaga sobrando**: faltou oferta boa (não baixe a régua; veja
  a skill promo-ofertas).
- Avisos "sem link de afiliado": loja sem conta, modo manual sem link ou API fora do ar. O post não entra.

Depois da fila, escreva os ganchos (skill promo-posts) e entregue o painel.

## 2. O painel (promo/fila/AAAA-MM-DD/painel.html)

Arquivo único (imagens embutidas), abre no navegador do computador ou do celular. Para cada post: cartão, prévia
no balão do WhatsApp, nota e motivos, e os botões:

| botão | faz |
|---|---|
| **1 · Copiar imagem** | copia o cartão; cole no canal (Ctrl+V) e o WhatsApp abre com campo de legenda |
| **2 · Copiar texto** | copia o texto; cole na legenda e envie |
| Abrir canal | abre o link do canal |
| Compartilhar | no celular, manda imagem + texto pelo menu de compartilhar |
| Baixar imagem | quando o navegador não copia imagem |
| Marcar postado / Pular | guarda no navegador e monta o comando do rodapé |

Ao fim da rodada a pessoa copia o comando do rodapé (`promo.py postado 12 13 --pulados 14`) e cola para o Claude,
ou roda. **Sem esse passo o banco não sabe o que foi ao ar** (e pode repetir oferta).

Fluxo mais rápido: WhatsApp Desktop/Web aberto de um lado, painel do outro. Uns 20 segundos por post.

## 3. Antes de cada rodada: conferir

```bash
python3 promo/lib/promo.py conferir --rodada 18:00
```
Relê a página de cada produto da rodada:
- subiu além de 2% ou esgotou → o post vira "expirado" (sai do painel);
- caiu → texto e cartão refeitos com o preço novo;
- não deu para ler (anti-robô, rede) → avisa para conferir no link antes de postar;
- ofertas da API (Shopee/AliExpress) → avisa para conferir no link (a API não tem "reler" barato);
- Mercado Livre → a página do produto pede verificação de conta para robô, então o preço é relido no perfil social de
  afiliado: o link do Gerador salvo no produto ou a página que o radar achou. Sem nenhum dos dois, avisa para conferir.

`reescrever` (trocar gancho ou título) mantém o link que o post já tem; só usa a regra `link_faltando` se o post não
tinha link nenhum.

Depois de conferir, abra o painel de novo (é regerado).

## 4. Registrar

```bash
python3 promo/lib/promo.py postado 12 13 15 --pulados 14
python3 promo/lib/promo.py status               # o que falta hoje
```

## 5. Celular e Telegram

```bash
python3 promo/lib/promo.py telegram celular --rodada 18:00   # manda a rodada para o seu chat com o bot
python3 promo/lib/promo.py telegram espelho                  # publica nos canais do Telegram (automático, oficial)
```
- **celular**: cada post chega como foto + legenda, com um cabeçalho "#id · canal · rodada". Encaminhar do
  Telegram para o WhatsApp não leva a legenda: no celular, salve a imagem e copie a legenda (segurar a mensagem →
  Copiar), ou abra o painel no celular e use **Compartilhar**.
- **espelho**: depois de postar no WhatsApp (ou junto), publica os mesmos posts nos canais do Telegram. Não repete
  o que já foi espelhado.

## 6. Problemas comuns

| sintoma | causa e saída |
|---|---|
| fila vazia | sem ofertas aprovadas válidas: `promo.py ofertas --status aprovada`; rode `dia` ou entre ofertas |
| "sem link de afiliado" | preencha a loja em `lojas.json` ou entre o link com `add --link` |
| cartão no lugar da foto | a loja bloqueou a imagem; o cartão sai com o nome da categoria (pode usar a foto da loja na mão) |
| sem imagem | Pillow não instalado (`pip install pillow`) ou `"imagem": null` no canal |
| copiar imagem não funciona | navegador sem permissão de área de transferência: use Baixar imagem e arraste para o WhatsApp |
| oferta acabou depois de postar | apague o post no canal (⋮ → apagar) ou responda com "encerrada"; registre com `postado` mesmo assim |
