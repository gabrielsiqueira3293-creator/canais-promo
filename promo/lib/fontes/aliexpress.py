"""AliExpress Portals (afiliados) · API aberta.

Endpoint: https://api-sg.aliexpress.com/sync
Chaves:   ALIEXPRESS_APP_KEY, ALIEXPRESS_APP_SECRET e ALIEXPRESS_TRACKING_ID em promo/.env
          (portals.aliexpress.com → conta de desenvolvedor no Open Platform → app de afiliado)
Assinatura: parâmetros em ordem alfabética, chave+valor colados, HMAC-SHA256 com o App Secret, em MAIÚSCULAS
            (sign_method=sha256). Se a API recusar a assinatura, confira na documentação do Open Platform.

Métodos usados:
  aliexpress.affiliate.product.query  ofertas por palavra-chave, em reais, entregando no Brasil
  aliexpress.affiliate.link.generate  link de afiliado de qualquer produto, com o tracking_id do canal

O tracking_id é o "subid" do AliExpress: crie um por canal no portal e ponha em lojas.json → aliexpress → subids.

Uso:
  python3 promo/lib/fontes/aliexpress.py buscar "mouse gamer" [--limite 20]
  python3 promo/lib/fontes/aliexpress.py link <url> [--tracking hardware]
"""
from __future__ import annotations

import hashlib
import hmac
import json
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from fontes import baixar, numero, oferta_vazia  # noqa: E402

ENDPOINT = "https://api-sg.aliexpress.com/sync"


def assinar(params: dict, segredo: str) -> str:
    texto = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(segredo.encode(), texto.encode(), hashlib.sha256).hexdigest().upper()


def chamar(metodo: str, **params) -> dict:
    chave, segredo = config.env("ALIEXPRESS_APP_KEY"), config.env("ALIEXPRESS_APP_SECRET")
    if not chave or not segredo:
        raise SystemExit("Faltam ALIEXPRESS_APP_KEY e ALIEXPRESS_APP_SECRET em promo/.env")
    p = {"app_key": chave, "method": metodo, "timestamp": str(int(time.time() * 1000)), "sign_method": "sha256",
         "format": "json", "v": "2.0"}
    p.update({k: str(v) for k, v in params.items() if v is not None})
    p["sign"] = assinar(p, segredo)
    corpo = urllib.parse.urlencode(p).encode()
    resp = json.loads(baixar(config.env("ALIEXPRESS_ENDPOINT", ENDPOINT), corpo,
                             {"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"}).decode())
    if "error_response" in resp:
        raise RuntimeError(f"AliExpress API: {resp['error_response']}")
    return resp


def _resultado(resp: dict) -> dict:
    corpo = next(iter(resp.values()))
    r = corpo.get("resp_result", {})
    if str(r.get("resp_code", "200")) != "200":
        raise RuntimeError(f"AliExpress API: {r.get('resp_msg')}")
    return r.get("result", {})


def gerar_link(url: str, tracking: str | None = None) -> str:
    res = _resultado(chamar("aliexpress.affiliate.link.generate", promotion_link_type=0, source_values=url,
                            tracking_id=tracking or config.env("ALIEXPRESS_TRACKING_ID")))
    links = res.get("promotion_links", {}).get("promotion_link", [])
    if not links:
        raise RuntimeError("AliExpress não gerou link (produto fora do programa?)")
    return links[0]["promotion_link"]


def buscar(palavra: str, limite: int = 20, ordem: str = "LAST_VOLUME_DESC", tracking: str | None = None) -> list[dict]:
    res = _resultado(chamar("aliexpress.affiliate.product.query", keywords=palavra, page_size=limite, sort=ordem,
                            target_currency="BRL", target_language="PT", ship_to_country="BR",
                            tracking_id=tracking or config.env("ALIEXPRESS_TRACKING_ID")))
    ofertas = []
    for p in res.get("products", {}).get("product", []):
        preco = numero(p.get("target_sale_price") or p.get("sale_price"))
        de = numero(p.get("target_original_price") or p.get("original_price"))
        ofertas.append(oferta_vazia(
            url=p.get("product_detail_url"), loja="aliexpress", titulo=p.get("product_title"), preco=preco,
            preco_de=de if de and preco and de > preco else None, imagem=p.get("product_main_image_url"),
            vendedor=p.get("shop_name"), comissao_pct=numero(str(p.get("commission_rate", "")).replace("%", "")),
            url_afiliado=p.get("promotion_link"), fonte="aliexpress-api",
            extra={"vendas": p.get("lastest_volume"), "avaliacao": p.get("evaluate_rate")},
        ))
    return ofertas


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("palavra")
    b.add_argument("--limite", type=int, default=20)
    l = sub.add_parser("link")
    l.add_argument("url")
    l.add_argument("--tracking")
    a = ap.parse_args()
    if a.cmd == "buscar":
        for o in buscar(a.palavra, a.limite):
            print(f"R$ {o['preco'] or 0:>9.2f}  com {o['comissao_pct']}%  {o['titulo'][:70]}")
    else:
        print(gerar_link(a.url, a.tracking))
