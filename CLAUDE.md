# canais-promo

Operação dos canais de promoção (pacote canal-promo). Skills em `.claude/skills/promo*`; comece pela `promo`.

- Canais ativos: bug-de-preco (vitrine), hardware, setup. Os outros 3 estão com `"ativo": false`.
- Nenhuma loja tem conta de afiliado ainda (veja `AFILIADOS.md`). Ao saber de uma aprovação, preencha `lojas.json`,
  ligue a loja e rode `promo.py verificar`.
- **Depois de todo comando que grava no banco** (`dia`, `coletar`, `vigiar`, `add`, `postado`, `vendas importar`,
  `seguidores`), faça commit e push de `promo/dados/promo.db`: a sessão na nuvem é apagada e o histórico de preço
  é o que não pode se perder.
- Chaves só em `promo/.env` (fora do git). Nunca peça chave no chat.
- Atualizar o motor: `bash <banco>/canal-promo/instalar.sh . --atualizar-codigo` (não mexe em config nem dados).
