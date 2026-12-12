"""Texto do post no formato do WhatsApp (*negrito*, _itálico_, ~riscado~) e versão para o Telegram.

Estrutura (cada linha só aparece se houver o dado):
  🎮 *PLACA DE VÍDEO RTX 4060 8GB GIGABYTE WINDFORCE*
  Roda tudo em Full HD no ultra e ainda sobra pra 1440p.       ← gancho (escrito pelo Claude, 1 linha)

  ~R$ 2.399,00~
  💰 *R$ 1.899,00* à vista
  💳 10x de R$ 199,90 sem juros
  🎟️ Cupom: *TECH10*
  🚚 Frete grátis
  📉 Menor preço em 90 dias

  🛒 KaBuM!: https://...

  _Link de afiliado: o preço é o mesmo pra você e o canal ganha uma comissão._

Regras fixas: preço riscado só com histórico real (vem da curadoria), aviso de afiliado em todo post, nada de
"últimas unidades"/"só hoje" que não dê para provar, no máximo 1 emoji por linha.
"""
from __future__ import annotations

import html
import json
import re

import categorias
import links

AVISO_PADRAO = "_Link de afiliado: o preço é o mesmo pra você e o canal ganha uma comissão._"
ESPACO_LINK = "[link]"  # lugar do link quando ele é colado à mão na hora de postar

GANCHOS = {  # reserva quando o Claude não escreveu o gancho
    "placa-de-video": "Placa pra jogar pesado sem gastar além da conta.",
    "processador": "Processador com preço bom pra montar ou fazer upgrade.",
    "placa-mae": "Base boa pra montar o PC sem dor de cabeça.",
    "memoria-ram": "Mais memória, menos travada.",
    "ssd": "Windows e jogos abrindo em segundos.",
    "fonte": "Fonte boa é seguro pro PC inteiro.",
    "gabinete": "Gabinete com espaço e ventilação pro setup.",
    "cooler": "Temperatura lá embaixo, desempenho lá em cima.",
    "monitor": "Upgrade que você sente no primeiro minuto de jogo.",
    "teclado": "Pra digitar e jogar com outra sensação.",
    "mouse": "Mira mais precisa por pouco.",
    "mousepad": "Detalhe que muda o setup.",
    "headset": "Som e microfone pra jogo e call.",
    "cadeira": "Suas costas agradecem.",
    "notebook": "Notebook com preço que vale a pena olhar.",
    "pc-pronto": "PC pronto pra ligar e jogar.",
    "celular": "Celular com preço abaixo do normal.",
    "fone": "Fone sem fio com preço de achado.",
}

PARTNUMBER = re.compile(r"\s*[-–|,]?\s*\b[A-Z0-9]{2,}(?:[-/][A-Z0-9]{2,}){1,}\b\s*$")


def brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def titulo_curto(titulo: str, limite: int = 70) -> str:
    """Corta o título de loja (enorme, com código de peça) num nome que cabe numa linha."""
    t = re.sub(r"\s+", " ", titulo).strip()
    for _ in range(2):
        t = PARTNUMBER.sub("", t).strip(" -–,|")
    if len(t) <= limite:
        return t
    for sep in (" - ", " – ", " | ", ", "):
        if sep in t[: limite + 10]:
            cand = t.split(sep)[0]
            if len(cand) >= 25:
                t = cand
                break
    if len(t) > limite:
        t = t[:limite].rsplit(" ", 1)[0].rstrip(",;-–")
    return t


def montar(post: dict, canal: dict) -> str:
    """Texto do post no estilo do canal: "curto" (padrão: chamada + produto + preço + parcelas) ou "completo"."""
    if canal.get("estilo", "curto") == "curto":
        return montar_curto(post, canal)
    return montar_completo(post, canal)


def montar_curto(post: dict, canal: dict) -> str:
    """Legenda curta para ir embaixo da foto inteira do produto:

        *CHAMADA EM CAIXA ALTA*

        ✅ Nome do produto
        🔥 ~R$ 1.199,99~ POR *R$ 999,99* no PIX
        💳 em até 10x de R$ 105,26 sem juros
        📉 Menor preço em 30 dias

        🛒 KaBuM!: <link>
        _Link de afiliado · preço de 12/12 às 14:31_
    Cupom, frete grátis, riscado e selo só aparecem quando existem (o riscado vem da curadoria: preço real)."""
    nome = post.get("titulo_curto") or titulo_curto(post["titulo"])
    chamada = post.get("gancho") or (GANCHOS.get(post["categoria"]) if canal.get("gancho_reserva", True) else None)
    linhas = []
    if chamada:
        linhas += [f"*{chamada.strip().rstrip('.!').upper()}*", ""]
    linhas.append(f"✅ {nome}")
    rotulo = post.get("rotulo_preco") or "à vista"
    riscado = post.get("riscado") if post.get("riscado") and post["riscado"] > post["preco"] * 1.02 else None
    preco = f"*{brl(post['preco'])}* {rotulo}".rstrip()
    linhas.append(f"🔥 ~{brl(riscado)}~ POR {preco}" if riscado else f"🔥 POR {preco}")
    if post.get("parcelas"):
        linhas.append(f"💳 em até {post['parcelas']}")
    if post.get("cupom"):
        linhas.append(f"🎟️ Cupom *{post['cupom']}*")
    if post.get("frete_gratis"):
        linhas.append("🚚 Frete grátis")
    if post.get("selo") and not post["selo"].startswith("-"):
        linhas.append(f"📉 {post['selo']}")
    linhas += ["", f"🛒 {links.nome_loja(post['loja'])}: {_link(post, canal)}"]
    if canal.get("assinatura"):
        linhas += ["", canal["assinatura"]]
    hora = _hora_do_preco(post.get("conferido")) if canal.get("mostrar_hora_preco", True) else ""
    if canal.get("aviso_no_post", True):
        aviso = canal.get("aviso_curto") or "Link de afiliado"
        linhas.append(f"_{aviso} · preço de {hora}_" if hora else f"_{aviso}_")
    elif hora:
        linhas.append(f"_Preço de {hora}_")
    return "\n".join(linhas).strip()


def _link(post: dict, canal: dict) -> str:
    """O link de afiliado do canal ou, quando ele ainda não existe, o espaço para colar na hora de postar."""
    return post.get("link") or canal.get("espaco_link") or ESPACO_LINK


def montar_completo(post: dict, canal: dict) -> str:
    """post: titulo, categoria, preco, riscado, parcelas, cupom, frete_gratis, selo, link, loja, gancho."""
    emoji = canal.get("emoji_por_categoria", True) and categorias.emoji(post["categoria"]) or canal.get("emoji", "🔥")
    nome = post.get("titulo_curto") or titulo_curto(post["titulo"])
    linhas = [f"{emoji} *{nome.upper() if canal.get('titulo_maiusculo', True) else nome}*"]
    gancho = post.get("gancho") or (GANCHOS.get(post["categoria"]) if canal.get("gancho_reserva", True) else None)
    if gancho:
        linhas.append(gancho.strip())
    linhas.append("")
    if post.get("riscado") and post["riscado"] > post["preco"] * 1.02:
        linhas.append(f"~{brl(post['riscado'])}~")
    rotulo = post.get("rotulo_preco") or "à vista"
    linhas.append(f"💰 *{brl(post['preco'])}* {rotulo}".rstrip())
    if post.get("parcelas"):
        linhas.append(f"💳 {post['parcelas']}")
    if post.get("cupom"):
        linhas.append(f"🎟️ Cupom: *{post['cupom']}*")
    if post.get("frete_gratis"):
        linhas.append("🚚 Frete grátis")
    if post.get("selo") and not post["selo"].startswith("-"):
        linhas.append(f"📉 {post['selo']}")
    linhas.append("")
    linhas.append(f"🛒 {links.nome_loja(post['loja'])}: {_link(post, canal)}")
    if canal.get("assinatura"):
        linhas += ["", canal["assinatura"]]
    linhas.append("")
    hora = _hora_do_preco(post.get("conferido"))
    if hora and canal.get("mostrar_hora_preco", True):
        linhas.append(f"_Preço conferido em {hora}; pode mudar a qualquer momento._")
    if canal.get("aviso_no_post", True):
        linhas.append(canal.get("aviso_afiliado") or AVISO_PADRAO)
    return "\n".join(linhas).strip()


def para_telegram(texto: str) -> str:
    """WhatsApp → HTML do Telegram (*b* _i_ ~s~)."""
    t = html.escape(texto, quote=False)
    t = re.sub(r"(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w_])_(?!\s)([^_\n]+?)(?<!\s)_(?![\w_])", r"<i>\1</i>", t)
    t = re.sub(r"(?<![\w~])~(?!\s)([^~\n]+?)(?<!\s)~(?![\w~])", r"<s>\1</s>", t)
    return t


def para_html(texto: str) -> str:
    """Prévia no painel, parecida com o balão do WhatsApp."""
    t = para_telegram(texto)
    t = re.sub(r"(https?://[^\s<]+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    return t.replace("\n", "<br>")


def _hora_do_preco(iso: str | None) -> str:
    """'2026-12-12T14:05:00' → '12/12 às 14:05' (a Amazon e o CDC pedem que o preço mostrado diga quando foi visto)."""
    m = re.match(r"\d{4}-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})", iso or "")
    return f"{m[2]}/{m[1]} às {m[3]}:{m[4]}" if m else ""


def dados_do_post(produto, oferta, canal_id: str, link: str) -> dict:
    av = json.loads(oferta["motivo"] or "{}")
    extra = json.loads(oferta["extra"] or "{}") if "extra" in oferta.keys() else {}
    return {
        "titulo": produto["titulo"], "categoria": produto["categoria"], "preco": oferta["preco"],
        "riscado": av.get("riscado"), "parcelas": oferta["parcelas"], "cupom": oferta["cupom"],
        "frete_gratis": bool(oferta["frete_gratis"]), "selo": av.get("selo"), "link": link,
        "loja": produto["loja"], "canal": canal_id,
        "rotulo_preco": "no PIX" if oferta["preco_pix"] else "à vista",
        "conferido": extra.get("conferido") or oferta["coletada"],
    }
