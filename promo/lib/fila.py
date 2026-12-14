"""Fila do dia: distribui as ofertas aprovadas nas rodadas de cada canal, escreve os posts, gera os cartões e
o painel (promo/fila/AAAA-MM-DD/painel.html) de onde vocês copiam e postam.

Rodada = um horário em que vocês postam em todos os canais de uma vez (ex.: 09:00, 12:30, 18:00, 21:00).
Cada canal diz quantos posts quer em cada rodada (canais.json → rodadas). A melhor oferta vai para a
"rodada nobre" do canal (a de maior cota; empate: a mais tarde). O mesmo produto não sai em dois canais na mesma
rodada: o segundo canal recebe na rodada seguinte.
"""
from __future__ import annotations

import base64
import json
import re
import mimetypes
from datetime import datetime
from pathlib import Path

import cartao
import config
import db
import links
import posts


def pasta_dia(dia: str) -> Path:
    return config.caminho("fila", dia)


def link_do_canal(con, produto, canal_id: str) -> tuple[str | None, str]:
    """Link de afiliado do produto para o canal (com cache). Usa a API da loja quando o modo é 'api'."""
    cache = con.execute("SELECT url FROM links WHERE produto_id = ? AND canal = ?", (produto["id"], canal_id)).fetchone()
    if cache:
        return cache["url"], "cache"
    url, como = links.afiliado(produto["url"], canal_id)
    if url is None and como == "api":
        sub = links.subid(produto["loja"], canal_id)
        try:
            if produto["loja"] == "shopee":
                from fontes import shopee
                url, como = shopee.gerar_link(produto["url"], sub), "api"
            elif produto["loja"] == "aliexpress":
                from fontes import aliexpress
                url, como = aliexpress.gerar_link(produto["url"], sub or None), "api"
        except Exception as e:  # noqa: BLE001
            como = f"API falhou: {e}"
            url = None
    if url is None and produto["url_afiliado"]:
        url, como = produto["url_afiliado"], "link salvo (sem subid do canal)"
    if url and config.lojas().get(produto["loja"], {}).get("encurtar"):
        try:
            url = links.encurtar(url)
        except Exception as e:  # noqa: BLE001 — sem encurtador, vai o link longo mesmo
            como += f" (não encurtou: {e})"
    if url:
        con.execute("INSERT OR REPLACE INTO links (produto_id, canal, url, criado) VALUES (?,?,?,?)",
                    (produto["id"], canal_id, url, db.iso()))
    return url, como


def link_sem_afiliado(produto, canal_id: str, como: str = "") -> tuple[str | None, str]:
    """Produto sem link de afiliado para o canal: regras.json → link_faltando decide. Devolve (link ou None, aviso).
    "loja": link normal da loja, sem comissão (o canal tem conteúdo enquanto a conta da loja não sai);
    "espaco": texto com [link] para colar na hora; "pular" (padrão): o post não é criado."""
    modo = config.regras().get("link_faltando")
    nome = produto["titulo"][:50]
    if modo == "loja":
        return produto["url"], f"{canal_id}: '{nome}' sai com o link normal da loja (sem comissão)"
    if modo == "espaco":
        return "", f"{canal_id}: '{nome}' sai com o espaço do link: cole o link na hora"
    return None, f"{canal_id}: sem link de afiliado para '{nome}' ({como})"


def _rodadas(canal: dict) -> list[tuple[str, int]]:
    r = canal.get("rodadas") or {"09:00": 1, "12:30": 1, "18:00": 1, "21:00": 1}
    return sorted(r.items())


def montar(con, dia: str | None = None, refazer: bool = False) -> dict:
    dia = dia or db.hoje()
    if refazer:
        con.execute("DELETE FROM posts WHERE status = 'fila' AND substr(rodada, 1, 10) = ?", (dia,))
    ocupado: dict[tuple[str, int], set] = {}  # (rodada) → produtos já usados nela
    for p in con.execute("SELECT produto_id, rodada FROM posts WHERE substr(rodada,1,10) = ? AND status != 'pulado'", (dia,)):
        ocupado.setdefault(p["rodada"], set()).add(p["produto_id"])
    avisos, criados = [], 0
    ofertas = con.execute("SELECT * FROM ofertas WHERE status = 'aprovada' AND expira > ? ORDER BY nota DESC",
                          (db.iso(),)).fetchall()
    # nicho primeiro: ele fica com a rodada nobre e o canal principal repete a oferta em outra rodada
    for canal in sorted(config.canais(), key=lambda c: c.get("tipo") == "principal"):
        rodadas = _rodadas(canal)
        vagas = {f"{dia} {h}": n for h, n in rodadas}
        for p in con.execute("SELECT rodada FROM posts WHERE canal = ? AND substr(rodada,1,10) = ? AND status != 'pulado'",
                             (canal["id"], dia)):
            if p["rodada"] in vagas:
                vagas[p["rodada"]] -= 1
        ordem = [f"{dia} {h}" for h, _ in sorted(rodadas, key=lambda r: (r[1], r[0]), reverse=True)]
        ja_no_canal = {r["produto_id"] for r in con.execute(
            "SELECT produto_id FROM posts WHERE canal = ? AND substr(rodada,1,10) = ?", (canal["id"], dia))}
        for o in ofertas:
            if canal["id"] not in json.loads(o["canais"] or "[]") or o["produto_id"] in ja_no_canal:
                continue
            livre = [r for r in ordem if vagas.get(r, 0) > 0 and o["produto_id"] not in ocupado.get(r, set())]
            if not livre:
                continue
            rodada = livre[0]
            produto = con.execute("SELECT * FROM produtos WHERE id = ?", (o["produto_id"],)).fetchone()
            link, como = link_do_canal(con, produto, canal["id"])
            if not link:
                link, aviso = link_sem_afiliado(produto, canal["id"], como)
                avisos.append(aviso)
                if link is None:
                    continue
            dados = posts.dados_do_post(produto, o, canal["id"], link)
            texto = posts.montar(dados, canal)
            con.execute("INSERT INTO posts (oferta_id, produto_id, canal, rodada, texto, status) VALUES (?,?,?,?,?, 'fila')",
                        (o["id"], produto["id"], canal["id"], rodada, texto))
            vagas[rodada] -= 1
            ocupado.setdefault(rodada, set()).add(produto["id"])
            ja_no_canal.add(produto["id"])
            criados += 1
    con.commit()
    gerar_cartoes(con, dia)
    arq = painel(con, dia)
    return {"dia": dia, "criados": criados, "avisos": avisos, "painel": str(arq)}


def tipo_imagem(canal: dict) -> str | None:
    """'original' (foto do site da loja sem edição), 'foto' (foto num quadrado branco), 'cartao' (cartão com a cor do
    canal) ou None (sem imagem). O modelo usa 'original'.
    Configs antigas sem "imagem" seguem o campo "cartao"."""
    if "imagem" in canal:
        return canal["imagem"] or None
    return "cartao" if canal.get("cartao", True) else None


def gerar_cartoes(con, dia: str) -> None:
    for p in con.execute("SELECT * FROM posts WHERE substr(rodada,1,10) = ? AND status = 'fila'", (dia,)).fetchall():
        canal = config.canal(p["canal"])
        modo = tipo_imagem(canal)
        if not modo:
            continue
        destino = pasta_dia(dia) / "cartoes" / f"{p['id']}-{p['canal']}.png"
        if p["imagem"] and Path(p["imagem"]).exists():
            continue
        o = con.execute("SELECT * FROM ofertas WHERE id = ?", (p["oferta_id"],)).fetchone()
        prod = con.execute("SELECT * FROM produtos WHERE id = ?", (p["produto_id"],)).fetchone()
        dados = posts.dados_do_post(prod, o, p["canal"], "")
        dados["imagem"] = prod["imagem"]
        dados["titulo_curto"] = p["titulo"]
        feito = None
        if modo == "original":
            feito = cartao.original(dados, destino)
        elif modo == "foto":
            feito = cartao.foto(dados, destino.with_suffix(".jpg"))
        if not feito:  # sem foto da loja (ou modo cartão): cartão com a cor do canal
            feito = cartao.gerar(dados, canal, destino.with_suffix(".png"))
        if feito:
            con.execute("UPDATE posts SET imagem = ? WHERE id = ?", (str(feito), p["id"]))
    con.commit()


def reescrever(con, post_id: int, gancho: str | None = None, titulo: str | None = None) -> None:
    """Troca gancho e/ou título curto de um post da fila e refaz texto e cartão."""
    p = con.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if not p:
        raise SystemExit(f"post {post_id} não existe")
    o = con.execute("SELECT * FROM ofertas WHERE id = ?", (p["oferta_id"],)).fetchone()
    prod = con.execute("SELECT * FROM produtos WHERE id = ?", (p["produto_id"],)).fetchone()
    canal = config.canal(p["canal"])
    # o link que o post já tem continua: o de afiliado (cache), senão o que está no texto, senão a regra link_faltando
    link = con.execute("SELECT url FROM links WHERE produto_id = ? AND canal = ?", (prod["id"], p["canal"])).fetchone()
    url = link["url"] if link else None
    if not url:
        no_texto = re.findall(r"https?://\S+", (p["texto"] or "").split("🛒")[-1])
        url = no_texto[-1] if no_texto else (link_sem_afiliado(prod, p["canal"])[0] or "")
    dados = posts.dados_do_post(prod, o, p["canal"], url)
    dados["gancho"] = gancho if gancho is not None else p["gancho"]
    dados["titulo_curto"] = titulo or p["titulo"]
    texto = posts.montar(dados, canal)
    con.execute("UPDATE posts SET texto = ?, gancho = ?, titulo = ?, imagem = NULL WHERE id = ?",
                (texto, dados["gancho"], dados["titulo_curto"], post_id))
    con.commit()


def _data_uri(caminho: str | None) -> str:
    if not caminho or not Path(caminho).exists():
        return ""
    tipo = mimetypes.guess_type(caminho)[0] or "image/png"
    return f"data:{tipo};base64,{base64.b64encode(Path(caminho).read_bytes()).decode()}"


def painel(con, dia: str) -> Path:
    modelo = (config.MODELOS / "painel.html").read_text(encoding="utf-8")
    canais = {c["id"]: c for c in config.ler_json("canais.json")["canais"]}
    itens = []
    for p in con.execute("SELECT * FROM posts WHERE substr(rodada,1,10) = ? ORDER BY rodada, canal, id", (dia,)).fetchall():
        prod = con.execute("SELECT titulo, imagem, loja FROM produtos WHERE id = ?", (p["produto_id"],)).fetchone()
        o = con.execute("SELECT nota, motivo FROM ofertas WHERE id = ?", (p["oferta_id"],)).fetchone()
        c = canais.get(p["canal"], {"nome": p["canal"]})
        itens.append({
            "id": p["id"], "canal": p["canal"], "canal_nome": c.get("nome", p["canal"]), "cor": c.get("cor", "#111827"),
            "link_canal": c.get("link") or "", "rodada": p["rodada"][11:16], "status": p["status"],
            "texto": p["texto"], "html": posts.para_html(p["texto"]),
            "imagem": _data_uri(p["imagem"]) or (prod["imagem"] or ""), "produto": prod["titulo"],
            "nota": o["nota"] if o else None, "motivos": (json.loads(o["motivo"] or "{}").get("motivos", []) if o else []),
        })
    dados = {"dia": dia, "gerado": datetime.now().strftime("%d/%m %H:%M"), "itens": itens,
             "comando": "python3 promo/lib/promo.py postado"}
    html = modelo.replace("/*DADOS*/null", json.dumps(dados, ensure_ascii=False).replace("</", "<\\/"))
    arq = pasta_dia(dia) / "painel.html"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(html, encoding="utf-8")
    (pasta_dia(dia) / "posts.json").write_text(json.dumps(
        [{k: v for k, v in i.items() if k not in ("imagem", "html")} for i in itens], ensure_ascii=False, indent=2),
        encoding="utf-8")
    return arq


def marcar(con, ids: list[int], status: str, envio: str = "painel", msg_id: str | None = None) -> int:
    n = 0
    for i in ids:
        cur = con.execute("UPDATE posts SET status = ?, postado_em = ?, envio = ?, msg_id = coalesce(?, msg_id) WHERE id = ?",
                          (status, db.iso() if status == "postado" else None, envio, msg_id, i))
        n += cur.rowcount
        if status == "postado":
            con.execute("UPDATE ofertas SET status = 'postada' WHERE id = (SELECT oferta_id FROM posts WHERE id = ?) "
                        "AND NOT EXISTS (SELECT 1 FROM posts WHERE oferta_id = ofertas.id AND status = 'fila')", (i,))
    con.commit()
    return n


def _ler_para_conferir(prod, oferta) -> dict:
    """Lê o preço atual. Mercado Livre não abre a página do produto para robô (pede verificação de conta), então
    o preço vem do perfil social de afiliado: o seu link do Gerador ou a página que o radar achou."""
    from fontes import pagina
    if prod["loja"] != "mercadolivre":
        return pagina.ler(prod["url"])
    from fontes import radar
    extra = json.loads(oferta["extra"] or "{}")
    candidatas = [u for u in (prod["url_afiliado"], (extra.get("radar") or {}).get("pagina")) if u and "/social/" in u]
    if not candidatas:
        raise ValueError("Mercado Livre só deixa conferir pelo link do Gerador ou pela página do radar")
    pid = links.id_produto(prod["url"], "mercadolivre")
    for u in candidatas:
        of = radar._ml_social(radar.baixar(u))
        if of and of.get("preco") and (not pid or links.id_produto(of["url"], "mercadolivre") == pid):
            return of
    raise ValueError("o produto não apareceu na página de afiliado do Mercado Livre")


def conferir(con, dia: str, rodada: str | None = None, tolerancia: float = 0.02, ids: list[int] | None = None) -> list[str]:
    """Relê o preço dos produtos da fila (os que vêm de página) antes de postar. Subiu além da tolerância ou
    esgotou: o post vira 'expirado'. Caiu: o texto é refeito com o preço novo."""
    from fontes import pagina
    import coleta
    sql = "SELECT * FROM posts WHERE status = 'fila' AND substr(rodada,1,10) = ?"
    args = [dia]
    if rodada:
        sql += " AND substr(rodada, 12, 5) = ?"
        args.append(rodada)
    if ids:
        sql += f" AND id IN ({','.join('?' * len(ids))})"
        args += ids
    relatorio = []
    vistos: dict[int, dict | Exception] = {}
    for p in con.execute(sql, args).fetchall():
        prod = con.execute("SELECT * FROM produtos WHERE id = ?", (p["produto_id"],)).fetchone()
        o = con.execute("SELECT * FROM ofertas WHERE id = ?", (p["oferta_id"],)).fetchone()
        if prod["loja"] in ("shopee", "aliexpress") and (o["fonte"] or "").endswith("-api"):
            relatorio.append(f"#{p['id']} {prod['loja']}: preço da API (confira no link antes de postar)")
            continue
        if prod["id"] not in vistos:
            try:
                vistos[prod["id"]] = _ler_para_conferir(prod, o)
            except Exception as e:  # noqa: BLE001
                vistos[prod["id"]] = e
        lido = vistos[prod["id"]]
        if isinstance(lido, Exception):
            relatorio.append(f"#{p['id']} não deu para conferir ({lido}): confira no link")
            continue
        novo = lido.get("preco_pix") or lido["preco"]
        if not lido.get("disponivel", True):
            marcar(con, [p["id"]], "expirado")
            relatorio.append(f"#{p['id']} ESGOTADO: post retirado da fila")
        elif novo > o["preco"] * (1 + tolerancia):
            marcar(con, [p["id"]], "expirado")
            coleta.registrar(con, lido, categoria=prod["categoria"])
            relatorio.append(f"#{p['id']} preço SUBIU de {posts.brl(o['preco'])} para {posts.brl(novo)}: retirado")
        elif novo < o["preco"] - 0.01:
            coleta.registrar(con, lido, categoria=prod["categoria"])
            nova = con.execute("SELECT * FROM ofertas WHERE produto_id = ? ORDER BY id DESC LIMIT 1", (prod["id"],)).fetchone()
            con.execute("UPDATE ofertas SET motivo = ?, nota = ?, canais = ?, status = 'aprovada' WHERE id = ?",
                        (o["motivo"], o["nota"], o["canais"], nova["id"]))
            con.execute("UPDATE posts SET oferta_id = ? WHERE id = ?", (nova["id"], p["id"]))
            reescrever(con, p["id"])
            relatorio.append(f"#{p['id']} preço CAIU para {posts.brl(novo)}: texto refeito")
        else:
            db.registrar_preco(con, prod["id"], novo, lido.get("preco_de"), "conferencia")
            extra = json.loads(o["extra"] or "{}")
            extra["conferido"] = db.iso(db.agora())
            con.execute("UPDATE ofertas SET extra = ? WHERE id = ?", (json.dumps(extra, ensure_ascii=False), o["id"]))
            reescrever(con, p["id"])
            relatorio.append(f"#{p['id']} ok ({posts.brl(novo)}), hora do preço atualizada")
    con.commit()
    gerar_cartoes(con, dia)
    painel(con, dia)
    return relatorio
