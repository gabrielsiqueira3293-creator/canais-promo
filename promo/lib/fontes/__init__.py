"""Fontes de ofertas. Toda fonte devolve dicionários no mesmo formato (ver oferta_vazia)."""
from __future__ import annotations

import gzip
import json
import urllib.request
import zlib

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Safari/537.36")


def oferta_vazia(**k) -> dict:
    base = {
        "url": None,            # link do produto na loja
        "loja": None,
        "titulo": None,
        "preco": None,          # menor preço à vista que vale para qualquer pessoa (PIX/boleto se a loja mostrar)
        "preco_de": None,       # preço "de" que a loja mostra (não confiar sem histórico)
        "preco_pix": None,
        "preco_normal": None,   # preço normal CONFERIDO fora (histórico de preço de outro site) — vale no começo,
        "preco_normal_fonte": None,  # enquanto não temos histórico próprio; diga a fonte
        "parcelas": None,       # texto, ex.: "10x de R$ 199,90 sem juros"
        "imagem": None,
        "marca": None,
        "vendedor": None,
        "disponivel": True,
        "cupom": None,
        "frete_gratis": False,
        "comissao_pct": None,
        "categoria_loja": None,
        "url_afiliado": None,
        "fonte": None,
    }
    base.update({k2: v for k2, v in k.items() if v is not None})
    return base


def baixar(url: str, dados: bytes | None = None, cabecalhos: dict | None = None, tempo: int = 25) -> bytes:
    h = {"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9", "Accept-Encoding": "gzip, deflate",
         "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"}
    h.update(cabecalhos or {})
    req = urllib.request.Request(url, data=dados, headers=h)
    with urllib.request.urlopen(req, timeout=tempo) as r:
        corpo = r.read()
        enc = (r.headers.get("Content-Encoding") or "").lower()
    if enc == "gzip":
        corpo = gzip.decompress(corpo)
    elif enc == "deflate":
        corpo = zlib.decompress(corpo)
    return corpo


def baixar_json(url: str, dados: dict | None = None, cabecalhos: dict | None = None) -> dict:
    corpo = json.dumps(dados).encode() if dados is not None else None
    h = {"Content-Type": "application/json"} if dados is not None else {}
    h.update(cabecalhos or {})
    return json.loads(baixar(url, corpo, h).decode("utf-8"))


def numero(v) -> float | None:
    """'R$ 1.899,90' → 1899.9 ; '1899.90' → 1899.9 ; 1899 → 1899.0"""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("R$", "").replace("\xa0", " ").strip()
    s = "".join(ch for ch in s if ch.isdigit() or ch in ",.")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if len(s.split(",")[-1]) <= 2 else s.replace(",", "")
    elif s.count(".") > 1 or (s.count(".") == 1 and len(s.split(".")[-1]) == 3):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None
