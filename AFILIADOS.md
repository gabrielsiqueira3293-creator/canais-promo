# Contas de afiliado: o que cadastrar e onde pôr

Nenhuma conta aprovada ainda, então todas as lojas estão desligadas em `promo/config/lojas.json`. O histórico de
preço já pode ser montado. O post só sai quando a loja tiver conta (**post sem link de afiliado não sai nunca**).

Cadastre de preferência com os canais já criados e com alguns posts: os programas pedem o link de onde você divulga.

**Site para pôr nos cadastros:** https://linktr.ee/bugdeprecotech (Linktree com os 3 canais). A Awin recusou o link do canal do
WhatsApp ("a URL deve ser acessível publicamente"), mas aceitou o Linktree. Use o mesmo endereço nas outras lojas.

Andamento:
- Mercado Livre: **aprovado** em 13/12. Link manual: Ferramentas → Gerador de links. Etiquetas: `bugtech` (Tech),
  `bughard` (Hardware), `bugsetup` (Setup). Marque a etiqueta do canal como "em uso" antes de gerar o link.
- Amazon: **inscrito** em 13/12, ID `bugdepreco04-20`. Conta provisória: um link precisa levar a um pedido em até
  180 dias (até 11/06/2027), senão o cadastro é revogado. IDs por canal: `bugdeprecotech-20` (Tech),
  `bugdeprecohard-20` (Hardware), `bugdeprecosetup-20` (Setup).
- KaBuM!/Awin: aprovado em 14/12. Publisher ID **3186938** (conta Bug de Preço), link automático ligado. Perfil completo em 14/12. Pedido de entrada no programa KaBuM BR feito em 13/12 (aba Pendente): confirmar em Anunciantes que está aprovado e que o ID do anunciante é 17729.
- Shopee: aprovado em 14/12. Falta pedir a **Open API** no painel; com o App ID e o Secret, criar as variáveis `SHOPEE_APP_ID` e `SHOPEE_SECRET` no ambiente da nuvem (menu do ambiente → Editar), nunca no chat. Sub IDs por canal: `bugtech`, `bughard`, `bugsetup`. Em 14/12: termos novos aceitos (comissões adicionais de marcas pagas em valor bruto a partir de 01/08/2026); informações fiscais enviadas às 17:26, em avaliação; falta ativar a conta Maree para receber a comissão (link "Como ativar?" no painel). Página Open API (affiliate.shopee.com.br/open_api): sem acesso, botão Aplicar desativado; é preciso pedir acesso ao suporte da Shopee.
- Pichau (Creator Network): solicitação enviada em 13/12, resposta em 3 a 5 dias úteis (olhar também o spam).

| ordem | loja | onde se cadastrar | o que me mandar depois / onde pôr |
|---|---|---|---|
| 1 | Mercado Livre | mercadolivre.com.br/l/afiliados-home | nada fixo: cada link sai do **Gerador de link** do painel e entra com `promo.py add <url> --link <link gerado>` |
| 2 | Shopee | affiliate.shopee.com.br (depois peça a **Open API** no painel) | `SHOPEE_APP_ID` e `SHOPEE_SECRET` em `promo/.env` |
| 3 | Amazon | associados.amazon.com.br | crie **3 IDs de rastreamento** (um por canal, ex.: `bugtech-20`, `bughw-20`, `bugsetup-20`) e ponha em `lojas.json → amazon → subids`. A conta fica provisória até as primeiras vendas qualificadas no prazo do programa |
| 4 | KaBuM! (Awin) | conta de publisher em awin.com, depois peça entrada no programa da KaBuM! | seu ID de publisher no lugar de `SEU_ID_AWIN`; confira o `awinmid` da KaBuM! no painel (o modelo usa 17729) |
| 5 | Pichau | afiliados.pichau.com.br (Pichau Creator Network). Nome, CPF e e-mail iguais aos da conta em pichau.com.br. Análise de 3 a 5 dias úteis | nada fixo: link do painel, como no Mercado Livre. O site bloqueia leitura automática (Cloudflare): mande link, link gerado e preço/print |
| 6 | Terabyte | cliente em terabyteshop.com.br + pedido no Programa de Parceiros | gere um link no painel e me mande: eu copio o nome e o valor do parâmetro de parceiro |

Ao ser aprovado numa loja: preencha o que a tabela diz, troque `"ativo": false` por `true` e rode
`python3 promo/lib/promo.py verificar`. Ou só me diga "fui aprovado na Shopee" que eu faço.

Chaves (Shopee, Telegram…) vão **só** no arquivo `promo/.env`, nunca no chat. Ele não vai para o git.
