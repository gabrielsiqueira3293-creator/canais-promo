"""Vendas, comissão e seguidores: o que cada canal está rendendo.

Vendas entram pelos relatórios CSV que as lojas exportam (Shopee, Amazon, Mercado Livre, Awin/KaBuM!, AliExpress,
Terabyte...). As colunas são reconhecidas pelo nome (pedido, valor, comissão, status, sub_id/tag/etiqueta). O
canal vem do subid: cada canal usa um código próprio em cada loja (lojas.json → subids), e o relatório da loja
traz esse código de volta.

Uso:
  promo.py vendas importar relatorio.csv --loja shopee
  promo.py seguidores bug-de-preco 1532
  promo.py relatorio [--dias 7]
"""
from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

import config
import db
from coleta import _norm
from fontes import numero

COLUNAS = {
    "data": ["data", "date", "datadopedido", "horadopedido", "ordertime", "orderdate", "datadacompra", "purchasetime",
             "datadavenda", "dataclique", "transactiondate", "datadeconversao", "data_pedido"],
    "pedido": ["pedido", "iddopedido", "orderid", "numerodopedido", "order", "idpedido", "transactionid", "idtransacao",
               "codigodopedido", "conversionid"],
    "produto": ["produto", "nomedoitem", "itemname", "productname", "nomedoproduto", "title", "titulo", "item", "descricao"],
    "valor": ["valordopedido", "orderamount", "valor", "purchasevalue", "saleamount", "valordavenda", "precodoitem",
              "itemprice", "totaldopedido", "valortotal", "revenue", "receita", "preco"],
    "comissao": ["comissao", "commission", "comissaototal", "estimatedcommission", "comissaodoafiliado", "earnings",
                 "ganhos", "comissaoestimada", "netcommission", "totalcommission", "comissaoliquida", "taxadeindicacao"],
    "status": ["status", "orderstatus", "statusdopedido", "situacao", "statusdacomissao", "commissionstatus"],
    "subid": ["subid", "subid1", "sub_id", "trackingid", "idderastreamento", "tag", "etiqueta", "clickref",
              "subids", "subid2", "trackingtag", "canal"],
}


def _mapear(cab: list[str]) -> dict[str, str]:
    """Nome exato primeiro; depois começo do nome ("Comissão total do afiliado(R$)" → comissaototal...)."""
    normais = {_norm(re.sub(r"\(?r\$\)?|\(brl\)|\(%\)", "", c, flags=re.I)): c for c in cab}
    mapa: dict[str, str] = {}
    for modo in ("exato", "prefixo"):
        for campo, nomes in COLUNAS.items():
            if campo in mapa:
                continue
            for n in nomes:
                achado = normais.get(n) if modo == "exato" else next(
                    (orig for nc, orig in normais.items() if nc.startswith(n) and orig not in mapa.values()), None)
                if achado and achado not in mapa.values():
                    mapa[campo] = achado
                    break
    return mapa


def canal_do_subid(loja: str, sub: str) -> str | None:
    if not sub:
        return None
    s = _norm(sub)
    lojas = config.lojas()
    for cid, codigo in lojas.get(loja, {}).get("subids", {}).items():
        if _norm(codigo) and _norm(codigo) in s:
            return cid
    for c in config.ler_json("canais.json")["canais"]:
        if _norm(c.get("subid") or c["id"]) and _norm(c.get("subid") or c["id"]) in s:
            return c["id"]
    return None


def importar(con, arquivo: Path, loja: str) -> dict:
    texto = arquivo.read_bytes().decode("utf-8-sig", "replace")
    try:
        dialeto = csv.Sniffer().sniff(texto[:4000], delimiters=",;\t")
    except csv.Error:
        dialeto = csv.excel
    linhas = list(csv.DictReader(io.StringIO(texto), dialect=dialeto))
    if not linhas:
        return {"novas": 0, "sem_canal": 0, "colunas": {}}
    mapa = _mapear(list(linhas[0].keys()))
    if "comissao" not in mapa:
        raise SystemExit(f"Não achei a coluna de comissão. Colunas do arquivo: {list(linhas[0].keys())}")
    novas = sem_canal = 0
    for i, l in enumerate(linhas):
        g = lambda c: (l.get(mapa[c]) or "").strip() if c in mapa else ""  # noqa: E731
        sub = g("subid")
        canal = canal_do_subid(loja, sub)
        sem_canal += canal is None
        pedido = g("pedido") or f"{arquivo.name}#{i}"
        cur = con.execute(
            "INSERT OR REPLACE INTO vendas (data, loja, canal, subid, pedido, produto, valor, comissao, status, origem)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (_data(g("data")), loja, canal, sub, pedido, g("produto")[:200], numero(g("valor")), numero(g("comissao")) or 0,
             g("status").lower(), arquivo.name))
        novas += cur.rowcount
    con.commit()
    return {"novas": novas, "sem_canal": sem_canal, "colunas": mapa}


def _data(v: str) -> str:
    v = v.strip()
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", v)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", v)
    return m.group(0) if m else db.agora().date().isoformat()


def seguidores(con, canal: str, numero_: int, dia: str | None = None) -> None:
    config.canal(canal)
    con.execute("INSERT OR REPLACE INTO seguidores (canal, data, numero) VALUES (?,?,?)",
                (canal, dia or db.agora().date().isoformat(), numero_))
    con.commit()


CANCELADAS = re.compile(r"cancel|recus|invalid|reject|devolv|estorn|refund")


def relatorio(con, dias: int = 7) -> tuple[str, dict]:
    fim = db.agora().date()
    ini = fim - timedelta(days=dias - 1)
    i_s, f_s = ini.isoformat(), fim.isoformat()
    canais = config.ler_json("canais.json")["canais"]
    por_canal = {}
    for c in canais:
        cid = c["id"]
        postados = con.execute("SELECT count(*) FROM posts WHERE canal = ? AND status = 'postado' AND substr(postado_em,1,10) BETWEEN ? AND ?",
                               (cid, i_s, f_s)).fetchone()[0]
        vendas = con.execute("SELECT * FROM vendas WHERE canal = ? AND data BETWEEN ? AND ?", (cid, i_s, f_s)).fetchall()
        validas = [v for v in vendas if not CANCELADAS.search(v["status"] or "")]
        seg = con.execute("SELECT data, numero FROM seguidores WHERE canal = ? ORDER BY data", (cid,)).fetchall()
        seg_ini = next((s["numero"] for s in reversed(seg) if s["data"] <= i_s), seg[0]["numero"] if seg else None)
        seg_fim = seg[-1]["numero"] if seg else None
        comissao = sum(v["comissao"] or 0 for v in validas)
        por_canal[cid] = {
            "nome": c.get("nome", cid), "postados": postados, "vendas": len(validas), "canceladas": len(vendas) - len(validas),
            "comissao": round(comissao, 2), "por_post": round(comissao / postados, 2) if postados else 0,
            "seguidores": seg_fim, "crescimento": (seg_fim - seg_ini) if seg_fim is not None and seg_ini is not None else None,
        }
    sem = con.execute("SELECT count(*), coalesce(sum(comissao),0) FROM vendas WHERE canal IS NULL AND data BETWEEN ? AND ?",
                      (i_s, f_s)).fetchone()
    cats = defaultdict(lambda: [0, 0.0])
    for p in con.execute("SELECT pr.categoria FROM posts p JOIN produtos pr ON pr.id = p.produto_id "
                         "WHERE p.status = 'postado' AND substr(p.postado_em,1,10) BETWEEN ? AND ?", (i_s, f_s)):
        cats[p["categoria"]][0] += 1
    lojas = defaultdict(lambda: [0, 0.0])
    for v in con.execute("SELECT loja, comissao, status FROM vendas WHERE data BETWEEN ? AND ?", (i_s, f_s)):
        if not CANCELADAS.search(v["status"] or ""):
            lojas[v["loja"]][0] += 1
            lojas[v["loja"]][1] += v["comissao"] or 0
    total = sum(x["comissao"] for x in por_canal.values()) + (sem[1] or 0)

    def brl(v):
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    md = [f"# Relatório dos canais · {ini:%d/%m} a {fim:%d/%m} ({dias} dias)", "",
          f"**Comissão no período: {brl(total)}** (vendas canceladas fora).", "",
          "| canal | posts | vendas | comissão | por post | seguidores | crescimento |", "|---|---:|---:|---:|---:|---:|---:|"]
    for cid, x in sorted(por_canal.items(), key=lambda kv: -kv[1]["comissao"]):
        cres = "—" if x["crescimento"] is None else f"{x['crescimento']:+d}"
        md.append(f"| {x['nome']} | {x['postados']} | {x['vendas']} | {brl(x['comissao'])} | {brl(x['por_post'])} | "
                  f"{x['seguidores'] if x['seguidores'] is not None else '—'} | {cres} |")
    if sem[0]:
        md += ["", f"{sem[0]} vendas ({brl(sem[1])}) sem canal: o link não tinha subid. Confira lojas.json → subids."]
    if lojas:
        md += ["", "## Lojas", "", "| loja | vendas | comissão |", "|---|---:|---:|"]
        md += [f"| {l} | {n} | {brl(v)} |" for l, (n, v) in sorted(lojas.items(), key=lambda kv: -kv[1][1])]
    if cats:
        md += ["", "## Categorias postadas", "", "| categoria | posts |", "|---|---:|"]
        md += [f"| {c} | {n} |" for c, (n, _) in sorted(cats.items(), key=lambda kv: -kv[1][0])]
    md += ["", "## Leituras automáticas", ""]
    md += leituras(por_canal) or ["- Poucos dados ainda: importe os relatórios das lojas e anote os seguidores toda semana."]
    texto = "\n".join(md) + "\n"
    arq = config.caminho("relatorios", f"{fim.isoformat()}-{dias}d.md")
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(texto, encoding="utf-8")
    return texto, {"arquivo": str(arq), "canais": por_canal, "total": total}


def leituras(por_canal: dict) -> list[str]:
    out = []
    com_posts = {k: v for k, v in por_canal.items() if v["postados"] >= 5}
    if len(com_posts) >= 2:
        media = sum(v["por_post"] for v in com_posts.values()) / len(com_posts)
        for cid, v in com_posts.items():
            if media and v["por_post"] >= media * 1.5:
                out.append(f"- **{v['nome']}** rende {v['por_post'] / media:.1f}× a média por post: vale aumentar a cota.")
            elif media and v["por_post"] <= media * 0.4:
                out.append(f"- **{v['nome']}** rende pouco por post: menos posts e nota mínima mais alta.")
    for cid, v in por_canal.items():
        if v["postados"] >= 10 and v["vendas"] == 0:
            out.append(f"- **{v['nome']}**: {v['postados']} posts e nenhuma venda atribuída. Confira o subid dos links.")
        if v["crescimento"] is not None and v["crescimento"] < 0:
            out.append(f"- **{v['nome']}** perdeu seguidores: reduza a frequência e suba a nota mínima.")
    return out
