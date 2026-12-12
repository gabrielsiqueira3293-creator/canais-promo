"""Shopee Afiliados · Open API (GraphQL) do Brasil.

Endpoint: https://open-api.affiliate.shopee.com.br/graphql
Chaves:   SHOPEE_APP_ID e SHOPEE_SECRET em promo/.env (painel de afiliados → Open API, depois da aprovação)
Assinatura: SHA256(AppId + Timestamp + Payload + Secret) em hexadecimal, no cabeçalho
  Authorization: SHA256 Credential=<AppId>, Timestamp=<unix s>, Signature=<assinatura>

Consultas usadas:
  productOfferV2   busca ofertas por palavra-chave (com comissão, desconto, vendas e o link de oferta)
  generateShortLink  link curto de afiliado de qualquer produto, com subIds (o canal, para o relatório)

Os nomes de campo seguem a documentação da Open API; se a Shopee mudar algum, o erro da API diz qual. Confira
na primeira execução com `promo.py shopee teste`.

Uso:
  python3 promo/lib/fontes/shopee.py buscar "rtx 4060" [--ordem vendas|comissao|preco|relevancia] [--limite 20]
  python3 promo/lib/fontes/shopee.py link <url> [--subid hardware]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from fontes import baixar, numero, oferta_vazia  # noqa: E402

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"
ORDENS = {"relevancia": 1, "vendas": 2, "preco_desc": 3, "preco": 4, "comissao": 5}

Q_OFERTAS = """query($keyword:String,$sortType:Int,$page:Int,$limit:Int){
 productOfferV2(keyword:$keyword,sortType:$sortType,page:$page,limit:$limit){
  nodes{itemId productName priceMin priceMax priceDiscountRate commissionRate sales ratingStar imageUrl
        shopName shopType productLink offerLink}
  pageInfo{page limit hasNextPage}
 }}"""
Q_LINK = """mutation($url:String!,$subIds:[String]){generateShortLink(input:{originUrl:$url,subIds:$subIds}){shortLink}}"""


def assinar(app_id: str, segredo: str, carga: str, ts: int) -> str:
    return hashlib.sha256(f"{app_id}{ts}{carga}{segredo}".encode()).hexdigest()


def _chaves() -> tuple[str, str]:
    app, seg = config.env("SHOPEE_APP_ID"), config.env("SHOPEE_SECRET")
    if not app or not seg:
        raise SystemExit("Faltam SHOPEE_APP_ID e SHOPEE_SECRET em promo/.env (painel de afiliados Shopee → Open API)")
    return app, seg


def consultar(query: str, variaveis: dict, endpoint: str | None = None) -> dict:
    app, seg = _chaves()
    carga = json.dumps({"query": query, "variables": variaveis}, separators=(",", ":"), ensure_ascii=False)
    ts = int(time.time())
    cab = {"Content-Type": "application/json",
           "Authorization": f"SHA256 Credential={app}, Timestamp={ts}, Signature={assinar(app, seg, carga, ts)}"}
    for tentativa in range(3):
        resp = json.loads(baixar(endpoint or config.env("SHOPEE_ENDPOINT", ENDPOINT), carga.encode(), cab).decode())
        erros = resp.get("errors")
        if erros and any("10030" in json.dumps(e) for e in erros) and tentativa < 2:
            time.sleep(2 ** (tentativa + 1))  # limite de chamadas: espera e tenta de novo
            continue
        if erros:
            raise RuntimeError(f"Shopee API: {json.dumps(erros, ensure_ascii=False)[:400]}")
        return resp["data"]
    raise RuntimeError("Shopee API: limite de chamadas")


def limpar_subid(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", s or "")[:50]


def gerar_link(url: str, subid: str | None = None) -> str:
    subids = [limpar_subid(subid)] if subid and limpar_subid(subid) else []
    return consultar(Q_LINK, {"url": url, "subIds": subids})["generateShortLink"]["shortLink"]


def buscar(palavra: str, ordem: str = "vendas", limite: int = 20, pagina: int = 1) -> list[dict]:
    dados = consultar(Q_OFERTAS, {"keyword": palavra, "sortType": ORDENS.get(ordem, 2), "page": pagina,
                                  "limit": limite})
    ofertas = []
    for n in dados["productOfferV2"]["nodes"]:
        preco = numero(n.get("priceMin"))
        desconto = numero(n.get("priceDiscountRate")) or 0
        de = round(preco / (1 - desconto / 100), 2) if preco and 0 < desconto < 95 else None
        ofertas.append(oferta_vazia(
            url=n.get("productLink"), loja="shopee", titulo=n.get("productName"), preco=preco, preco_de=de,
            imagem=n.get("imageUrl"), vendedor=n.get("shopName"),
            comissao_pct=round((numero(n.get("commissionRate")) or 0) * 100, 2),
            url_afiliado=n.get("offerLink"), fonte="shopee-api",
            extra={"vendas": n.get("sales"), "nota": n.get("ratingStar"), "loja_oficial": n.get("shopType") in (1, [1]) or
                   (isinstance(n.get("shopType"), list) and 1 in n["shopType"])},
        ))
    return ofertas


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("palavra")
    b.add_argument("--ordem", default="vendas", choices=list(ORDENS))
    b.add_argument("--limite", type=int, default=20)
    l = sub.add_parser("link")
    l.add_argument("url")
    l.add_argument("--subid")
    a = ap.parse_args()
    if a.cmd == "buscar":
        for o in buscar(a.palavra, a.ordem, a.limite):
            print(f"R$ {o['preco']:>9.2f}  com {o['comissao_pct']}%  {o['titulo'][:70]}  {o['url_afiliado']}")
    else:
        print(gerar_link(a.url, a.subid))
