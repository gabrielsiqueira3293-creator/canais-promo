# canais-promo

Operação dos canais de promoção (pacote canal-promo). Skills em `.claude/skills/promo*`; comece pela `promo`.

- Canais ativos: bug-de-preco (vitrine), hardware, setup. Os outros 3 estão com `"ativo": false`.
- Lojas ligadas: Amazon (ID por canal, link automático) e Mercado Livre (link manual do Gerador). Esperando: KaBuM!
  (Awin), Shopee, Pichau (veja `AFILIADOS.md`). Ao saber de uma aprovação, preencha `lojas.json`, ligue a loja e rode
  `promo.py verificar`. Enquanto a KaBuM! não tem conta, `regras.json → link_faltando: "loja"` põe o link normal.
- Rotina automática (tarefas agendadas):
  - 8h13 e 17h13: sessão nova lê os preços (`coletar`: varredura das categorias da KaBuM! + vigiados), `curar`,
    commit do banco.
  - 8h41, 12h11, 17h41 e 20h41: a sessão principal do dono monta a fila, confere a rodada, entrega no chat as fotos e
    legendas da próxima rodada (9h, 12h30, 18h, 21h), marca como postados e faz commit do banco.
- **Depois de todo comando que grava no banco** (`dia`, `coletar`, `vigiar`, `add`, `postado`, `vendas importar`,
  `seguidores`), faça commit e push de `promo/dados/promo.db`: a sessão na nuvem é apagada e o histórico de preço
  é o que não pode se perder.
- Chaves só em `promo/.env` (fora do git). Nunca peça chave no chat.
- Atualizar o motor: `bash <banco>/canal-promo/instalar.sh . --atualizar-codigo` (não mexe em config nem dados).
