"""Entrada de ofertas no banco: link avulso, planilha CSV, lista de produtos vigiados e APIs das lojas.

Toda oferta passa por registrar(): classifica a categoria, cria/atualiza o produto, grava o preço no histórico
e abre uma oferta 'nova' para a curadoria. O histórico é o que permite dizer "menor preço em 90 dias" sem
inventar: quanto antes um produto entra na lista de vigiados, mais cedo ele tem histórico.
"""
from __future__ import annotations

import csv
import io
import re
import time
import unicodedata
from datetime import timedelta
from pathlib import Path

import categorias
import config
import db
import links
from fontes import numero, oferta_vazia


def registrar(con, of: dict, vigiar: bool = False, preco_alvo: float | None = None,
              categoria: str | None = None, so_se_caiu: bool = False,
              janela_horas: float = 1) -> tuple[int, int | None]:
    """Grava produto, preço e oferta. Devolve (produto_id, oferta_id). Sem preço ou indisponível: só o produto.

    so_se_caiu (varredura de categoria): o preço sempre vai para o histórico, mas a oferta só é aberta quando o
    preço caiu pelo menos 1% desde a leitura anterior. Centenas de produtos com preço parado não viram oferta."""
    if not of.get("url") or not of.get("titulo"):
        raise ValueError("oferta sem url ou título")
    url = links.limpar(of["url"])
    loja = of.get("loja") or links.loja_de(url)
    cat = categoria or of.get("categoria") or categorias.classificar(of["titulo"], of.get("categoria_loja"))
    pid = db.upsert_produto(con, {
        "chave": links.chave(url), "loja": loja, "url": url, "url_afiliado": of.get("url_afiliado"),
        "titulo": of["titulo"].strip(), "marca": of.get("marca"), "categoria": cat, "imagem": of.get("imagem"),
        "vendedor": of.get("vendedor"), "vigiar": vigiar, "preco_alvo": preco_alvo,
    })
    preco = of.get("preco_pix") or of.get("preco")
    if not preco:
        return pid, None
    anterior = con.execute("SELECT preco FROM precos WHERE produto_id = ? AND disponivel = 1 ORDER BY data DESC LIMIT 1",
                           (pid,)).fetchone()
    db.registrar_preco(con, pid, preco, of.get("preco_de"), of.get("fonte") or "", of.get("disponivel", True),
                       janela_horas=janela_horas)
    if not of.get("disponivel", True):
        return pid, None
    validade = config.regras()["validade_oferta_horas"]
    aberta = con.execute("SELECT id FROM ofertas WHERE produto_id = ? AND status IN ('nova','aprovada') "
                         "AND abs(preco - ?) < 0.01 AND expira > ?", (pid, preco, db.iso())).fetchone()
    if aberta:
        con.execute("UPDATE ofertas SET expira = ?, cupom = coalesce(?, cupom), preco_normal = coalesce(?, preco_normal),"
                    " preco_normal_fonte = coalesce(?, preco_normal_fonte) WHERE id = ?",
                    (db.iso(db.agora() + timedelta(hours=validade)), of.get("cupom"), of.get("preco_normal"),
                     of.get("preco_normal_fonte"), aberta["id"]))
        return pid, aberta["id"]
    if so_se_caiu and not (anterior and preco < anterior["preco"] * 0.99):
        return pid, None
    # preço novo derruba as ofertas abertas antigas do mesmo produto
    con.execute("UPDATE ofertas SET status = 'substituida' WHERE produto_id = ? AND status IN ('nova','aprovada')", (pid,))
    cur = con.execute(
        "INSERT INTO ofertas (produto_id, preco, preco_de_loja, preco_pix, preco_normal, preco_normal_fonte, parcelas, cupom,"
        " frete_gratis, comissao_pct, fonte, coletada, expira, extra) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (pid, preco, of.get("preco_de"), of.get("preco_pix"), of.get("preco_normal"), of.get("preco_normal_fonte"),
         of.get("parcelas"), of.get("cupom"),
         int(bool(of.get("frete_gratis"))), of.get("comissao_pct"), of.get("fonte"), db.iso(),
         db.iso(db.agora() + timedelta(hours=validade)), db.js(of.get("extra") or {})),
    )
    return pid, cur.lastrowid


# ---------------------------------------------------------------- planilha CSV

APELIDOS = {
    "url": ["url", "link", "linkdoproduto", "productlink", "urldoproduto", "produtourl"],
    "titulo": ["titulo", "nome", "produto", "productname", "nomedoproduto", "title", "item", "itemname"],
    "preco": ["preco", "precopor", "price", "valor", "por", "precoavista", "saleprice", "preco_atual"],
    "preco_de": ["precode", "de", "originalprice", "precooriginal", "listprice", "precoantigo"],
    "preco_pix": ["precopix", "pix", "avista"],
    "preco_normal": ["preconormal", "precoreferencia", "referencia", "normal", "precohabitual", "precomedio"],
    "preco_normal_fonte": ["preconormalfonte", "fontenormal", "fontereferencia", "conferidoem", "fontedopreconormal"],
    "parcelas": ["parcelas", "parcelamento", "installments"],
    "cupom": ["cupom", "coupon", "codigo"],
    "url_afiliado": ["linkafiliado", "urlafiliado", "linkdeafiliado", "offerlink", "shortlink", "afiliado", "linkcurto"],
    "imagem": ["imagem", "image", "imageurl", "foto", "img"],
    "loja": ["loja", "store", "shop"],
    "categoria": ["categoria", "category"],
    "frete_gratis": ["fretegratis", "frete", "freeshipping"],
    "comissao_pct": ["comissao", "comissaopct", "commissionrate", "commission"],
    "vigiar": ["vigiar", "monitorar", "watch"],
    "preco_alvo": ["precoalvo", "alvo", "target"],
}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def mapear_colunas(cabecalho: list[str]) -> dict[str, str]:
    mapa = {}
    normais = {_norm(c): c for c in cabecalho}
    for campo, nomes in APELIDOS.items():
        for n in nomes:
            if n in normais and normais[n] not in mapa.values():
                mapa[campo] = normais[n]
                break
    return mapa


def _sim(v) -> bool:
    return _norm(str(v)) in ("sim", "s", "yes", "y", "1", "true", "x", "gratis")


def ler_csv(caminho: Path) -> list[dict]:
    bruto = caminho.read_bytes()
    texto = bruto.decode("utf-8-sig", "replace")
    try:
        dialeto = csv.Sniffer().sniff(texto[:4000], delimiters=",;\t")
    except csv.Error:
        dialeto = csv.excel
    linhas = list(csv.DictReader(io.StringIO(texto), dialect=dialeto))
    if not linhas:
        return []
    mapa = mapear_colunas(list(linhas[0].keys()))
    if "url" not in mapa:
        raise SystemExit(f"{caminho.name}: não achei a coluna do link (url/link). Colunas: {list(linhas[0].keys())}")
    saida = []
    for l in linhas:
        g = lambda c: (l.get(mapa[c]) or "").strip() if c in mapa else ""  # noqa: E731
        if not g("url"):
            continue
        saida.append({
            "of": oferta_vazia(
                url=g("url"), titulo=g("titulo") or None, preco=numero(g("preco")), preco_de=numero(g("preco_de")),
                preco_pix=numero(g("preco_pix")), preco_normal=numero(g("preco_normal")),
                preco_normal_fonte=g("preco_normal_fonte") or None, parcelas=g("parcelas") or None, cupom=g("cupom") or None,
                url_afiliado=g("url_afiliado") or None, imagem=g("imagem") or None, loja=g("loja") or None,
                frete_gratis=_sim(g("frete_gratis")), comissao_pct=numero(g("comissao_pct")), fonte=f"csv:{caminho.name}",
                categoria=g("categoria") or None,
            ),
            "vigiar": _sim(g("vigiar")),
            "preco_alvo": numero(g("preco_alvo")),
        })
    return saida


def completar_pela_pagina(of: dict) -> dict:
    """Linha de planilha sem título ou sem preço: tenta ler a página."""
    if of.get("titulo") and of.get("preco"):
        return of
    from fontes import pagina
    lido = pagina.ler(of["url"])
    for k, v in lido.items():
        if not of.get(k) and v:
            of[k] = v
    of["fonte"] = (of.get("fonte") or "") + "+pagina"
    return of


# ---------------------------------------------------------------- vigiados e APIs

def reler_vigiados(con, limite: int = 200, idade_min_horas: float = 0) -> tuple[int, list[str]]:
    """Relê a página de cada produto vigiado (lojas sem API). Devolve (quantos foram relidos, erros).
    idade_min_horas: pula o que já foi lido há pouco (por exemplo, pela varredura de categoria da mesma rodada)."""
    from fontes import pagina
    erros = []
    # pausa entre leituras (segundos): ler dezenas de páginas em sequência rápida é o que faz a loja bloquear
    pausa = float(config.env("PROMO_PAUSA") or 2.5)
    corte = db.iso(db.agora() - timedelta(hours=idade_min_horas))
    lidos = 0
    for i, p in enumerate(con.execute("SELECT * FROM produtos WHERE vigiar = 1 AND atualizado <= ? ORDER BY atualizado"
                                      " LIMIT ?", (corte, limite)).fetchall()):
        if i and pausa > 0 and p["loja"] not in ("127.0.0.1", "localhost"):
            time.sleep(pausa)
        try:
            of = pagina.ler(p["url"])
            of["url_afiliado"] = p["url_afiliado"]
            registrar(con, of, vigiar=True, categoria=p["categoria"])
            lidos += 1
        except Exception as e:  # noqa: BLE001 — uma loja fora do ar não para as outras
            erros.append(f"{p['loja']} #{p['id']} {p['titulo'][:40]}: {e}")
        con.commit()
    return lidos, erros


def coletar_apis(con) -> tuple[int, list[str]]:
    """Roda as buscas de promo/config/fontes.json nas APIs ligadas (Shopee, AliExpress)."""
    cfg = config.ler_json("fontes.json", {})
    total, erros = 0, []
    for loja, modulo in (("shopee", "fontes.shopee"), ("aliexpress", "fontes.aliexpress")):
        c = cfg.get(loja, {})
        if not c.get("ativo"):
            continue
        mod = __import__(modulo, fromlist=["buscar"])
        for busca in c.get("buscas", []):
            palavra = busca if isinstance(busca, str) else busca["palavra"]
            cat = None if isinstance(busca, str) else busca.get("categoria")
            try:
                kw = {"limite": c.get("limite", 20)}
                if loja == "shopee":
                    kw["ordem"] = c.get("ordem", "vendas")
                for of in mod.buscar(palavra, **kw):
                    if c.get("preco_minimo") and (of["preco"] or 0) < c["preco_minimo"]:
                        continue
                    if c.get("comissao_minima") and (of["comissao_pct"] or 0) < c["comissao_minima"]:
                        continue
                    registrar(con, of, categoria=cat)
                    total += 1
            except Exception as e:  # noqa: BLE001
                erros.append(f"{loja} '{palavra}': {e}")
            con.commit()
    return total, erros


def varrer_listas(con) -> tuple[int, int, list[str]]:
    """Varredura das páginas de categoria e de promoção da KaBuM! (fontes.json → "kabum" → "listas").
    Cada leitura traz até 100 produtos com preço no PIX, no cartão, parcelas e foto. Todo preço entra no
    histórico; só vira oferta o que caiu desde a leitura anterior. Devolve (produtos lidos, ofertas abertas, erros)."""
    from fontes import kabum
    c = config.ler_json("fontes.json", {}).get("kabum", {})
    if not c.get("ativo"):
        return 0, 0, []
    pausa = float(config.env("PROMO_PAUSA") or 2.5)
    lidos = abertas = 0
    erros: list[str] = []
    vistos: set[str] = set()
    for i, lista in enumerate(c.get("listas", [])):
        caminho = lista if isinstance(lista, str) else lista["caminho"]
        dica = None if isinstance(lista, str) else lista.get("categoria")
        if i and pausa > 0:
            time.sleep(pausa)
        try:
            ofertas = kabum.listar(caminho, paginas=int(c.get("paginas", 1)), por_pagina=int(c.get("por_pagina", 100)),
                                   ordem=c.get("ordem", "most_searched"), base=c.get("base", kabum.BASE), pausa=pausa)
        except Exception as e:  # noqa: BLE001 — uma categoria fora do ar não para as outras
            erros.append(f"kabum {caminho}: {e}")
            continue
        for of in ofertas:
            if of["url"] in vistos:
                continue
            vistos.add(of["url"])
            if of["extra"].get("marketplace") and not c.get("incluir_marketplace", False):
                continue
            if c.get("preco_minimo") and (of.get("preco_pix") or of["preco"] or 0) < c["preco_minimo"]:
                continue
            if dica and not of.get("categoria_loja"):
                of["categoria_loja"] = dica
            try:
                _, oid = registrar(con, of, so_se_caiu=True, janela_horas=float(c.get("repetir_preco_horas", 20)))
                lidos += 1
                abertas += bool(oid)
            except Exception as e:  # noqa: BLE001
                erros.append(f"kabum {of['url'][-60:]}: {e}")
        con.commit()
    return lidos, abertas, erros


def radar(con) -> dict:
    """Canais públicos de promoção no Telegram como DICA (fontes.json → "radar"). De cada post só entram o link
    e o preço anunciado; o produto é lido na loja (preço conferido quando a loja deixa) e vai para a curadoria
    com o nosso link. Devolve a contagem: canais, dicas, ofertas abertas, conferidas, pulados e erros."""
    import json as _json
    from datetime import timezone

    from fontes import radar as rd
    c = config.ler_json("fontes.json", {}).get("radar", {})
    res = {"canais": 0, "dicas": 0, "abertas": 0, "conferidas": 0, "pulados": {}, "erros": []}
    if not c.get("ativo"):
        return res
    estado_arq = config.caminho("dados", "radar.json")
    estado = _json.loads(estado_arq.read_text(encoding="utf-8")) if estado_arq.exists() else {}
    aceitas = set(c.get("lojas") or ["kabum", "terabyte", "pichau", "mercadolivre", "amazon"])
    pausa = float(config.env("PROMO_PAUSA") or 2.5)
    agora = db.agora()
    agora = agora.replace(tzinfo=timezone.utc) if agora.tzinfo is None else agora
    vistos: set[str] = set()

    def pular(motivo: str) -> None:
        res["pulados"][motivo] = res["pulados"].get(motivo, 0) + 1

    for canal in c.get("canais", []):
        canal = canal.lstrip("@")
        try:
            nome, dicas, pulados = rd.dicas(canal, horas=float(c.get("horas", 6)), depois_de=int(estado.get(canal, 0)),
                                            base=c.get("base", rd.BASE), agora=agora)
        except Exception as e:  # noqa: BLE001 — um canal fora do ar não para os outros
            res["erros"].append(f"radar {canal}: {e}")
            continue
        res["canais"] += 1
        for k, v in pulados.items():
            res["pulados"][k] = res["pulados"].get(k, 0) + v
        for d in dicas:
            estado[canal] = max(int(estado.get(canal, 0)), d["numero"])
            loja_link = links.loja_de(d["link"])
            if loja_link in links.LOJAS and loja_link not in aceitas:
                pular(f"loja {links.nome_loja(loja_link)} desligada no radar")
                continue
            res["dicas"] += 1
            if pausa > 0 and not d["link"].startswith(("http://127.0.0.1", "http://localhost")):
                time.sleep(pausa)
            try:
                final, pagina = rd.resolver(d["link"])
                loja = links.loja_de(final)
                if loja in links.LOJAS and loja not in aceitas:
                    pular(f"loja {links.nome_loja(loja)} desligada no radar")
                    continue
                of, conferido, obs = rd.produto(final, pagina, d["texto"])
            except Exception as e:  # noqa: BLE001
                res["erros"].append(f"radar {d['post']}: {e}")
                continue
            if not of or not of.get("titulo"):
                res["erros"].append(f"radar {d['post']}: {obs or 'produto não encontrado'}")
                continue
            cat = categorias.classificar(of["titulo"], of.get("categoria_loja"))
            if cat == "outros" and not c.get("aceitar_outros"):
                pular("fora do nicho")
                continue
            chave = links.chave(of["url"])
            if chave in vistos:
                pular("repetida em outro canal")
                continue
            vistos.add(chave)
            anunciado = d["preco_anunciado"]
            preco = of.get("preco_pix") or of.get("preco")
            if conferido and anunciado and preco and preco > anunciado * float(c.get("tolerancia", 1.05)) and not d["cupom"]:
                pular("preço na loja já subiu")
                registrar(con, dict(of, fonte=f"radar:{canal}"), categoria=cat, so_se_caiu=True)
                continue
            if not conferido and not c.get("aceitar_sem_conferir", True):
                pular("preço sem conferir")
                continue
            if not preco and anunciado:
                of["preco"] = anunciado
            # cupom citado pelo outro canal pode ser cupom PESSOAL dele (a venda conta para ele): não vai para o
            # post, a menos que fontes.json → radar → levar_cupom seja true. Fica guardado na dica para consulta.
            if c.get("levar_cupom"):
                of["cupom"] = of.get("cupom") or d["cupom"]
            of["fonte"] = f"radar:{canal}"
            of["extra"] = dict(of.get("extra") or {}, radar={
                "canal": canal, "nome_canal": nome, "post": d["post"], "preco_anunciado": anunciado,
                "conferido": bool(conferido), "obs": obs, "cupom_do_canal": d["cupom"],
                # página pública que mostra o preço (perfil social do ML): a conferência antes da rodada relê ela
                "pagina": final if loja == "mercadolivre" and "/social/" in final else None})
            try:
                _, oid = registrar(con, of, categoria=cat)
            except Exception as e:  # noqa: BLE001
                res["erros"].append(f"radar {d['post']}: {e}")
                continue
            res["abertas"] += bool(oid)
            res["conferidas"] += bool(oid and conferido)
        con.commit()
    estado_arq.parent.mkdir(parents=True, exist_ok=True)
    estado_arq.write_text(_json.dumps(estado, indent=2) + "\n", encoding="utf-8")
    return res
