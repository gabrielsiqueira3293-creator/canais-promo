# canais-promo

Operação dos canais de promoção de tecnologia no WhatsApp: **Bug de Preço Tech** (vitrine), **Bug de Preço
Hardware** e **Bug de Preço Setup**. Motor e skills do pacote `canal-promo` do Banco de Skills Siqueira.

- `canais/CANAIS.md`: nome, descrição, foto e mensagem fixada de cada canal.
- `AFILIADOS.md`: contas de afiliado a abrir e onde pôr cada ID.
- `promo/config/`: canais, lojas, regras, fontes e envio.
- `promo/dados/promo.db`: histórico de preço, ofertas, posts e vendas (vai para o git; é o que não pode se perder).

## Dia a dia (no Claude Code, dentro deste repositório)

- "faz o dia dos canais" → coleta, curadoria, fila e painel (`python3 promo/lib/promo.py dia`).
- Abra `promo/fila/AAAA-MM-DD/painel.html`, cole cada post no canal e diga quais foram postados.
- "quanto vendeu na semana?" → importa os relatórios das lojas e gera o relatório.

Comandos: `python3 promo/lib/promo.py --help`.
