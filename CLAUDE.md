# canais-promo

Operação dos canais de promoção (pacote canal-promo). Skills em `.claude/skills/promo*`; comece pela `promo`.

- Canais ativos: bug-de-preco (vitrine), hardware, setup. Os outros 3 estão com `"ativo": false`.
- Lojas ligadas: Amazon (ID por canal, link automático), KaBuM! (Awin, publisher 3186938, link automático) e Mercado
  Livre (link manual do Gerador). Shopee aprovada: falta a Open API (SHOPEE_APP_ID e SHOPEE_SECRET como variáveis do
  ambiente; aí ligue a loja e ponha "shopee" nas lojas do radar). Esperando: Pichau (veja `AFILIADOS.md`). Sem link de
  afiliado (Mercado Livre manual), `regras.json → link_faltando: "loja"` põe o link normal.
- Rotina automática (tarefas agendadas):
  - 8h13 e 17h13: sessão nova lê os preços (`coletar`: varredura das categorias da KaBuM! + radar do Telegram +
    vigiados), `curar`, commit de `promo/dados/`.
  - 8h41, 12h11, 17h41 e 20h41: a sessão principal do dono lê o radar (`coletar --so radar`), monta a fila, confere a rodada, entrega no chat as fotos e
    legendas da próxima rodada (9h, 12h30, 18h, 21h), marca como postados e faz commit do banco.
- Radar (`fontes.json → radar`): lê os canais públicos do Telegram peperaiohardware, pcdofafapromo, mmpromo,
  gpcrpromo, promobit e nerdofertas como DICA (só link e preço anunciado; produto conferido na loja; texto e foto
  deles nunca). Lojas aceitas: KaBuM!, Terabyte, Pichau, Mercado Livre e Amazon; ponha `"shopee"` em `lojas` quando
  a Shopee aprovar (a maioria das dicas de hardware é da Shopee). Amazon entra com o preço anunciado: conferir antes
  de postar. Último post lido de cada canal em `promo/dados/radar.json`.
- **Depois de todo comando que grava no banco** (`dia`, `coletar`, `vigiar`, `add`, `postado`, `vendas importar`,
  `seguidores`), faça commit e push de `promo/dados/` (promo.db e radar.json): a sessão na nuvem é apagada e o histórico de preço
  é o que não pode se perder.
- Chaves só em `promo/.env` (fora do git). Nunca peça chave no chat.
- Atualizar o motor: `bash <banco>/canal-promo/instalar.sh . --atualizar-codigo` (não mexe em config nem dados).
