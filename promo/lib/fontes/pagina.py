"""Lê preço, título e imagem da página de produto de qualquer loja.

Ordem de leitura (a primeira que der preço vence):
  1. JSON-LD schema.org Product (offers.price / lowPrice / priceSpecification) — KaBuM!, Terabyte, Pichau,
     Magalu, Amazon e a maioria das lojas publicam
  2. metatags de produto (product:price:amount, og:price:amount, itemprop="price")
  3. __NEXT_DATA__ das lojas em Next.js (procura price/priceWithDiscount/oldPrice)

Loja que bloqueia robô (Cloudflare, captcha) devolve erro: a oferta entra pelo `promo.py add` com o preço
digitado, ou pela API da loja. Não invente preço.

Uso: python3 promo/lib/fontes/pagina.py <url> [--html arquivo.html]
"""
from __future__ import annotations

import html as htmlmod
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fontes import baixar, numero, oferta_vazia  # noqa: E402
import links  # noqa: E402

RE_LD = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.S | re.I)
RE_META = re.compile(r'<meta\s+([^>]+)>', re.I)
RE_ATTR = re.compile(r'([a-zA-Z:_-]+)\s*=\s*("([^"]*)"|\'([^\']*)\')')
RE_NEXT = re.compile(r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', re.S | re.I)
RE_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)


def _produtos_ld(no) -> list[dict]:
    achados = []
    if isinstance(no, list):
        for x in no:
            achados += _produtos_ld(x)
    elif isinstance(no, dict):
        tipo = no.get("@type")
        tipos = tipo if isinstance(tipo, list) else [tipo]
        if any(t in ("Product", "ProductGroup", "IndividualProduct") for t in tipos if isinstance(t, str)):
            achados.append(no)
        for k in ("@graph", "mainEntity", "itemListElement", "item"):
            if k in no:
                achados += _produtos_ld(no[k])
    return achados


def _preco_offers(offers) -> tuple[float | None, float | None, bool | None, str | None]:
    """(preço, preço "de", disponível, vendedor) de um nó offers."""
    if isinstance(offers, list):
        melhores = [_preco_offers(o) for o in offers]
        melhores = [m for m in melhores if m[0]]
        if not melhores:
            return None, None, None, None
        return min(melhores, key=lambda m: m[0])
    if not isinstance(offers, dict):
        return None, None, None, None
    preco = numero(offers.get("price")) or numero(offers.get("lowPrice"))
    de = numero(offers.get("highPrice")) if offers.get("@type") == "AggregateOffer" else None
    spec = offers.get("priceSpecification")
    specs = spec if isinstance(spec, list) else [spec] if spec else []
    for s in specs:
        if not isinstance(s, dict):
            continue
        v = numero(s.get("price"))
        if not v:
            continue
        tipo = str(s.get("priceType", "")).lower()
        if "strikethrough" in tipo or "listprice" in tipo:
            de = v
        elif not preco or v < preco:
            preco = v
    disp = offers.get("availability")
    disponivel = None if disp is None else not re.search(r"OutOfStock|SoldOut|Discontinued", str(disp), re.I)
    vend = offers.get("seller")
    vendedor = vend.get("name") if isinstance(vend, dict) else (vend if isinstance(vend, str) else None)
    if preco is None and "offers" in offers:
        return _preco_offers(offers["offers"])
    return preco, de, disponivel, vendedor


def _texto(v) -> str | None:
    if isinstance(v, dict):
        v = v.get("name") or v.get("url") or v.get("contentUrl")
    if isinstance(v, list):
        v = v[0] if v else None
        return _texto(v)
    return htmlmod.unescape(str(v)).strip() if v else None


def _metas(html: str) -> dict[str, str]:
    m = {}
    for bruto in RE_META.findall(html):
        attrs = {a[0].lower(): (a[2] or a[3]) for a in RE_ATTR.findall(bruto)}
        nome = attrs.get("property") or attrs.get("name") or attrs.get("itemprop")
        if nome and "content" in attrs:
            m.setdefault(nome.lower(), htmlmod.unescape(attrs["content"]))
    return m


def _busca_next(no, profundidade=0) -> dict:
    """Procura no __NEXT_DATA__ o primeiro dicionário com cara de produto (nome + preço)."""
    if profundidade > 12:
        return {}
    if isinstance(no, dict):
        chaves = {k.lower(): k for k in no}
        tem_preco = any(k in chaves for k in ("price", "pricewithdiscount", "pricepix", "saleprice", "bestprice"))
        tem_nome = any(k in chaves for k in ("name", "title", "productname"))
        if tem_preco and tem_nome:
            return no
        for v in no.values():
            r = _busca_next(v, profundidade + 1)
            if r:
                return r
    elif isinstance(no, list):
        for v in no[:50]:
            r = _busca_next(v, profundidade + 1)
            if r:
                return r
    return {}


def _acha(no, teste, profundidade=0):
    """Primeiro dicionário do JSON que passa no teste (busca em profundidade, limitada)."""
    if profundidade > 14:
        return None
    if isinstance(no, dict):
        if teste(no):
            return no
        filhos = no.values()
    elif isinstance(no, list):
        filhos = no[:80]
    else:
        return None
    for v in filhos:
        r = _acha(v, teste, profundidade + 1)
        if r is not None:
            return r
    return None


def _complemento_next(html: str, of: dict) -> None:
    """Lojas em Next.js (ex.: KaBuM!) guardam no __NEXT_DATA__ o que o JSON-LD não diz: o preço no PIX separado do
    preço no cartão, o preço antigo e o parcelamento. Completa a oferta sem trocar o produto lido."""
    m = RE_NEXT.search(html)
    if not m:
        return
    try:
        dados = json.loads(m.group(1))
    except json.JSONDecodeError:
        return
    alvo = _acha(dados, lambda d: isinstance(d.get("prices"), dict) and "priceWithDiscount" in d["prices"])
    if not alvo:
        return
    pr = alvo["prices"]
    cheio, pix, antigo = numero(pr.get("price")), numero(pr.get("priceWithDiscount")), numero(pr.get("oldPrice"))
    if cheio and pix and pix < cheio - 0.01:
        of["preco"], of["preco_pix"] = cheio, pix
    elif pix or cheio:
        of["preco"] = pix or cheio
    if antigo and antigo > (of["preco"] or 0) + 0.01:
        of["preco_de"] = antigo
    inst = alvo.get("installment") if isinstance(alvo.get("installment"), dict) else \
        _acha(dados, lambda d: isinstance(d.get("installment"), int) and "amount" in d) or {}
    n, valor = inst.get("installment"), numero(inst.get("amount"))
    if isinstance(n, int) and n > 1 and valor:
        reais = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        of["parcelas"] = f"{n}x de R$ {reais}" + (" sem juros" if inst.get("hasFee") is False else "")
    if alvo.get("available") is False:
        of["disponivel"] = False
    # a mesma foto principal no maior tamanho que a loja oferece (KaBuM!: p < m < g < gg)
    medias = [m for m in alvo.get("medias") or [] if isinstance(m, dict) and isinstance(m.get("images"), dict)]
    if medias:
        tamanhos = medias[0]["images"]
        for k in ("original", "gg", "g", "m"):
            if isinstance(tamanhos.get(k), str) and tamanhos[k].startswith("http"):
                of["imagem"] = tamanhos[k]
                break


def ler_html(html: str, url: str) -> dict:
    of = oferta_vazia(url=links.limpar(url), loja=links.loja_de(url), fonte="pagina")
    for bloco in RE_LD.findall(html):
        try:
            dados = json.loads(bloco.strip().rstrip(";"))
        except json.JSONDecodeError:
            try:
                dados = json.loads(re.sub(r"[\x00-\x1f]", " ", bloco.strip()))
            except json.JSONDecodeError:
                continue
        for p in _produtos_ld(dados):
            preco, de, disp, vend = _preco_offers(p.get("offers"))
            if not preco and p.get("hasVariant"):
                preco, de, disp, vend = _preco_offers([v.get("offers") for v in p["hasVariant"] if isinstance(v, dict)])
            if preco:
                of.update(titulo=_texto(p.get("name")), preco=preco, preco_de=de, imagem=_texto(p.get("image")),
                          marca=_texto(p.get("brand")), vendedor=vend, categoria_loja=_texto(p.get("category")))
                if disp is not None:
                    of["disponivel"] = disp
                break
        if of["preco"]:
            break
    _complemento_next(html, of)
    metas = _metas(html)
    if not of["preco"]:
        for k in ("product:price:amount", "og:price:amount", "price", "product:sale_price:amount"):
            if numero(metas.get(k)):
                of["preco"] = numero(metas[k])
                break
        de = numero(metas.get("product:original_price:amount"))
        if de:
            of["preco_de"] = de
    if not of["preco"]:
        m = RE_NEXT.search(html)
        if m:
            try:
                p = _busca_next(json.loads(m.group(1)))
            except json.JSONDecodeError:
                p = {}
            if p:
                low = {k.lower(): v for k, v in p.items()}
                precos = [numero(low.get(k)) for k in ("pricewithdiscount", "pricepix", "saleprice", "bestprice", "price")]
                precos = [x for x in precos if x]
                if precos:
                    of["preco"] = min(precos)
                    of["preco_de"] = numero(low.get("oldprice") or low.get("listprice") or low.get("pricefrom"))
                    of["titulo"] = of["titulo"] or _texto(low.get("name") or low.get("title") or low.get("productname"))
    of["titulo"] = of["titulo"] or metas.get("og:title") or (_texto(RE_TITLE.search(html).group(1)) if RE_TITLE.search(html) else None)
    of["imagem"] = of["imagem"] or metas.get("og:image")
    if of["preco_de"] and of["preco"] and of["preco_de"] <= of["preco"]:
        of["preco_de"] = None
    return of


def ler(url: str) -> dict:
    if links.encurtado(url):
        raise ValueError("link encurtado: abra no navegador e cole o link completo do produto")
    html = baixar(url).decode("utf-8", "replace")
    if re.search(r"captcha|cf-chl|Attention Required|robot check", html[:20000], re.I) and "ld+json" not in html:
        raise ValueError(f"{links.loja_de(url)} bloqueou a leitura automática (captcha/anti-robô)")
    of = ler_html(html, url)
    if not of["preco"]:
        raise ValueError("não achei o preço na página (sem JSON-LD/metatag). Digite o preço com promo.py add")
    return of


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--html", help="ler de um arquivo salvo em vez de baixar")
    a = ap.parse_args()
    r = ler_html(Path(a.html).read_text(encoding="utf-8"), a.url) if a.html else ler(a.url)
    print(json.dumps(r, ensure_ascii=False, indent=2))
