"""KaBuM!: leitura de páginas de categoria e de promoção (até 100 produtos por leitura).

A página de categoria da KaBuM! (ex.: /hardware/placa-de-video-vga) é Next.js: o __NEXT_DATA__ traz, em
props.pageProps.data (um JSON dentro de texto), a lista catalogServer.data com preço no cartão, preço no PIX,
preço antigo, parcelamento, foto original, estoque, vendedor e avaliação de cada produto. Uma leitura cobre
uma categoria inteira de "mais procurados", então o histórico cresce para centenas de produtos com poucas
leituras por dia, sem abrir produto por produto.

Uso: python3 promo/lib/fontes/kabum.py /hardware/placa-de-video-vga [paginas]
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

if __package__ in (None, ""):  # rodando como script: promo/lib no caminho
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fontes import baixar, numero, oferta_vazia

BASE = "https://www.kabum.com.br"
RE_NEXT = re.compile(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)


def _brl(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def item(d: dict, base: str = BASE) -> dict | None:
    """Um produto da lista da KaBuM! no formato de oferta. None se faltar código, nome ou preço."""
    code, nome = d.get("code"), (d.get("name") or "").strip()
    cheio, pix, antigo = numero(d.get("price")), numero(d.get("priceWithDiscount")), numero(d.get("oldPrice"))
    # oferta por tempo limitado (Oferta Ninja, campanhas): o preço vem em "offer" e vale enquanto ela durar e
    # tiver estoque; vencida ou esgotada, vale o preço normal
    oferta = d.get("offer") if isinstance(d.get("offer"), dict) else {}
    fim = oferta.get("endsAt")
    if (isinstance(fim, (int, float)) and fim < time.time()) or oferta.get("quantityAvailable") == 0:
        oferta = {}
    if numero(oferta.get("priceWithDiscount")):
        pix = numero(oferta["priceWithDiscount"])
        cheio = numero(oferta.get("price")) or cheio
    if not code or not nome or not (cheio or pix):
        return None
    of = oferta_vazia(
        url=f"{base}/produto/{code}/{d.get('friendlyName') or ''}".rstrip("/"),
        loja="kabum", titulo=nome, fonte="kabum-lista",
        marca=(d.get("manufacturer") or {}).get("name") if isinstance(d.get("manufacturer"), dict) else None,
        vendedor=d.get("sellerName") or None, categoria_loja=d.get("category") or None,
    )
    if cheio and pix and pix < cheio - 0.01:
        of["preco"], of["preco_pix"] = cheio, pix
    else:
        of["preco"] = pix or cheio
    if antigo and antigo > (of["preco"] or 0) + 0.01:
        of["preco_de"] = antigo
    parc = (d.get("maxInstallment") or "").strip()
    if re.match(r"^\d{1,2}x de R\$ ?[\d.,]+", parc) and not parc.startswith("1x"):
        of["parcelas"] = parc
    img = d.get("image") or ((d.get("images") or [None])[0])
    if isinstance(img, str) and img.startswith("http"):
        of["imagem"] = img
    if d.get("available") is False:  # "quantity" vem 0 nos produtos de parceiros mesmo com estoque: não usar
        of["disponivel"] = False
    extra = {}
    if oferta:
        extra["relampago"] = True
        if oferta.get("endsAt"):
            extra["relampago_ate"] = oferta["endsAt"]
    if d.get("averageRating"):
        extra["nota_clientes"] = d["averageRating"]
        extra["avaliacoes"] = d.get("ratingCount")
    extra["marketplace"] = bool(d.get("sellerId")) or (d.get("sellerName") not in (None, "", "KaBuM!"))
    of["extra"] = extra
    return of


def ler_html(html: str, base: str = BASE) -> tuple[list[dict], dict]:
    """Produtos de uma página de lista e a paginação ({"total": páginas, "itens": produtos na categoria})."""
    m = RE_NEXT.search(html)
    if not m:
        raise ValueError("página sem __NEXT_DATA__ (a KaBuM! mudou o site ou bloqueou a leitura)")
    dados = json.loads(m.group(1))
    bruto = dados.get("props", {}).get("pageProps", {}).get("data")
    if isinstance(bruto, str):
        bruto = json.loads(bruto)
    cat = (bruto or {}).get("catalogServer") if isinstance(bruto, dict) else None
    if not isinstance(cat, dict) or not isinstance(cat.get("data"), list):
        raise ValueError("página sem lista de produtos (catalogServer)")
    produtos = [o for o in (item(d, base) for d in cat["data"] if isinstance(d, dict)) if o]
    pag = cat.get("pagination") or {}
    meta = cat.get("meta") or {}
    return produtos, {"total": pag.get("total") or meta.get("totalPagesCount") or 1,
                      "itens": meta.get("totalItemsCount")}


def listar(caminho: str, paginas: int = 1, por_pagina: int = 100, ordem: str = "most_searched",
           base: str = BASE, pausa: float = 0) -> list[dict]:
    """Lê as primeiras `paginas` páginas de uma categoria ou promoção. `caminho` como no site:
    /hardware/placa-de-video-vga, /promocao/HARDWAREKABUM..."""
    if caminho.startswith("http"):
        caminho = re.sub(r"^https?://[^/]+", "", caminho)
    caminho = caminho.split("?")[0]
    saida: list[dict] = []
    vistos: set[str] = set()
    for n in range(1, max(1, paginas) + 1):
        if n > 1 and pausa > 0:
            time.sleep(pausa)
        q = urlencode({"page_number": n, "page_size": por_pagina, "sort": ordem})
        html = baixar(f"{base}{caminho}?{q}").decode("utf-8", "replace")
        produtos, pag = ler_html(html, base)
        for of in produtos:
            if of["url"] not in vistos:
                vistos.add(of["url"])
                saida.append(of)
        if n >= int(pag.get("total") or 1):
            break
    return saida


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for of in listar(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1):
        p = of.get("preco_pix") or of["preco"]
        print(f"R$ {_brl(p):>10}  {'(mkt) ' if of['extra'].get('marketplace') else ''}{of['titulo'][:80]}")
