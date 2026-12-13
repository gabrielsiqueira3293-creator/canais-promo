"""Loja de cada link, link limpo, chave do produto e link de afiliado por canal.

Cada loja em promo/config/lojas.json tem um "modo" de link:
  tag      acrescenta parâmetros ao link limpo (Amazon: tag=seuid-20; Terabyte/Mercado Livre: os parâmetros que
           aparecem no link gerado no painel de vocês)
  modelo   monta o link a partir de um modelo, como o deeplink da Awin para a KaBuM!:
           https://www.awin1.com/cread.php?awinmid=17729&awinaffid=SEUID&clickref={subid}&ued={url_codificada}
  api      a fonte da loja gera o link pela API oficial (Shopee e AliExpress: fontes/shopee.py, fontes/aliexpress.py)
  manual   vocês colam o link gerado no painel da loja (vale para qualquer loja)

Marcadores aceitos em parâmetros e modelos: {url} {url_codificada} {id} {subid} {canal}.
{subid} é o código do canal naquela loja (lojas.json → subids → canal, senão o "subid" do canal em canais.json).
É ele que diz, no relatório da loja, qual canal vendeu.

Uso: python3 promo/lib/links.py <url> [--canal hardware]
"""
from __future__ import annotations

import argparse
import re
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

import config

# loja: (padrão do domínio, nome para mostrar)
LOJAS = {
    "amazon": (r"(^|\.)amazon\.com\.br$|(^|\.)amzn\.to$|(^|\.)a\.co$", "Amazon"),
    "mercadolivre": (r"(^|\.)mercadolivre\.com(\.br)?$|(^|\.)mercadolibre\.com$|^meli\.la$", "Mercado Livre"),
    "shopee": (r"(^|\.)shopee\.com\.br$|(^|\.)shp\.ee$|(^|\.)s\.shopee\.com\.br$", "Shopee"),
    "aliexpress": (r"(^|\.)aliexpress\.(com|us)$|(^|\.)s\.click\.aliexpress\.com$|(^|\.)a\.aliexpress\.com$", "AliExpress"),
    "kabum": (r"(^|\.)kabum\.com\.br$", "KaBuM!"),
    "terabyte": (r"(^|\.)terabyteshop\.com\.br$", "Terabyte"),
    "pichau": (r"(^|\.)pichau\.com\.br$", "Pichau"),
    "magalu": (r"(^|\.)magazineluiza\.com\.br$|(^|\.)magazinevoce\.com\.br$|(^|\.)magalu\.com$", "Magalu"),
    "casasbahia": (r"(^|\.)casasbahia\.com\.br$", "Casas Bahia"),
    "americanas": (r"(^|\.)americanas\.com\.br$", "Americanas"),
    "girafa": (r"(^|\.)girafa\.com\.br$", "Girafa"),
    "fastshop": (r"(^|\.)fastshop\.com\.br$", "Fast Shop"),
    "samsung": (r"(^|\.)samsung\.com$", "Samsung"),
    "dell": (r"(^|\.)dell\.com$", "Dell"),
}

ENCURTADOS = ("amzn.to", "a.co", "shp.ee", "s.shopee.com.br", "s.click.aliexpress.com", "a.aliexpress.com",
              "mercadolivre.com/sec", "mercadolivre.com.br/social", "meli.la")

# parâmetros de rastreio que nunca entram no link limpo
LIXO = re.compile(r"^(utm_|gclid|fbclid|ref|ref_|tag|psc|th|smid|spm|scm|sp_atk|xptdk|algo|aff|afsrc|dib|"
                  r"pd_rd|pf_rd|qid|sr|keywords|crid|sprefix|matt_|tracking_id|awc|clickref|gad|srsltid|_branch)",
                  re.I)


def loja_de(url: str) -> str:
    host = urlsplit(url if "://" in url else "https://" + url).hostname or ""
    host = host.lower().removeprefix("www.")
    for loja, (pad, _) in LOJAS.items():
        if re.search(pad, host):
            return loja
    return host or "desconhecida"


def nome_loja(loja: str) -> str:
    return LOJAS.get(loja, (None, loja.capitalize()))[1]


def encurtado(url: str) -> bool:
    u = url.lower().split("://", 1)[-1].removeprefix("www.")
    return any(u.startswith(e) for e in ENCURTADOS)


def id_produto(url: str, loja: str | None = None) -> str | None:
    loja = loja or loja_de(url)
    u = urlsplit(url)
    caminho = u.path
    pads = {
        "amazon": r"/(?:dp|gp/product|gp/aw/d|exec/obidos/ASIN)/([A-Z0-9]{10})",
        "mercadolivre": r"(MLB-?\d{6,12})",
        "shopee": r"-i\.(\d+)\.(\d+)|/product/(\d+)/(\d+)",
        "aliexpress": r"/item/(\d+)\.html",
        "kabum": r"/produto/(\d+)",
        "terabyte": r"/produto/(\d+)",
        "magalu": r"/p/([a-z0-9]{6,})",
    }
    if loja in pads:
        m = re.search(pads[loja], caminho, re.I)
        if m:
            grupos = [g for g in m.groups() if g]
            if loja == "mercadolivre":
                return grupos[0].upper().replace("-", "")
            return ".".join(grupos)
    if loja == "pichau" and caminho.strip("/"):
        return caminho.strip("/").split("/")[-1]
    return None


def limpar(url: str) -> str:
    """Tira rastreio, fragmento e caminho de busca. Amazon vira /dp/ASIN."""
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    loja = loja_de(url)
    u = urlsplit(url)
    esquema = "http" if u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost") else "https"
    if loja == "amazon":
        asin = id_produto(url, loja)
        if asin:
            return f"https://www.amazon.com.br/dp/{asin}"
    if loja == "mercadolivre" and "/p/MLB" in u.path:
        return urlunsplit(("https", u.netloc, u.path, "", ""))
    q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=False) if not LIXO.match(k)]
    if loja in ("shopee", "aliexpress", "kabum", "terabyte", "pichau", "magalu"):
        q = []
    return urlunsplit((esquema, u.netloc.lower(), u.path.rstrip("/") or "/", urlencode(q), ""))


def chave(url: str) -> str:
    loja = loja_de(url)
    pid = id_produto(url, loja)
    return f"{loja}:{pid}" if pid else f"{loja}:{limpar(url)}"


def subid(loja: str, canal_id: str | None) -> str:
    cfg = config.lojas().get(loja, {})
    mapa = cfg.get("subids", {})
    if not canal_id:
        return mapa.get("_padrao", "")
    if canal_id in mapa:
        return mapa[canal_id]
    if "_padrao" in mapa:
        return mapa["_padrao"]
    try:
        c = config.canal(canal_id)
    except SystemExit:
        return canal_id
    return c.get("subid") or canal_id


def _preencher(modelo: str, url: str, loja: str, canal_id: str | None) -> str:
    return (modelo.replace("{url_codificada}", quote(url, safe=""))
            .replace("{url}", url)
            .replace("{id}", id_produto(url, loja) or "")
            .replace("{subid}", quote(subid(loja, canal_id), safe=""))
            .replace("{canal}", canal_id or ""))


def afiliado(url: str, canal_id: str | None = None, manual: str | None = None) -> tuple[str | None, str]:
    """Devolve (link de afiliado, como foi feito). None quando a loja precisa de link manual ou de API e ele
    não veio: o post não sai sem link de afiliado."""
    loja = loja_de(url)
    cfg = config.lojas().get(loja)
    if manual:
        return manual, "manual"
    if not cfg or not cfg.get("ativo", True):
        return None, f"loja '{loja}' sem conta de afiliado em lojas.json"
    modo = cfg.get("modo", "manual")
    limpo = limpar(url)
    if modo == "tag":
        params = {k: _preencher(str(v), limpo, loja, canal_id) for k, v in cfg.get("parametros", {}).items()}
        if not params or "SEU_" in str(params).upper() or not all(params.values()):
            return None, f"{loja}: preencha os parâmetros (e os subids) em lojas.json"
        u = urlsplit(limpo)
        q = parse_qsl(u.query) + list(params.items())
        return urlunsplit((u.scheme, u.netloc, u.path, urlencode(q), "")), "tag"
    if modo == "modelo":
        modelo = cfg.get("modelo", "")
        if not modelo or "SEU_" in modelo.upper():
            return None, f"{loja}: preencha o modelo de link em lojas.json"
        return _preencher(modelo, limpo, loja, canal_id), "modelo"
    if modo == "api":
        return None, "api"  # quem chama usa a fonte da loja (gerar_link)
    return None, f"{loja}: modo manual — cole o link gerado no painel da loja"


def encurtar(url: str) -> str:
    """Encurta o link (opcional, por loja: lojas.json → "encurtar": true). Serviço em regras.json → "encurtador":
    "isgd" (grátis, sem chave) ou "bitly" (BITLY_TOKEN em promo/.env). Confira se o programa da loja aceita link
    encurtado antes de ligar: alguns exigem o link oficial."""
    import json as _json
    from fontes import baixar
    servico = config.regras().get("encurtador", "isgd")
    if servico == "bitly":
        token = config.env("BITLY_TOKEN")
        if not token:
            raise RuntimeError("falta BITLY_TOKEN em promo/.env")
        r = _json.loads(baixar("https://api-ssl.bitly.com/v4/shorten", _json.dumps({"long_url": url}).encode(),
                               {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}).decode())
        return r["link"]
    curto = baixar("https://is.gd/create.php?format=simple&url=" + quote(url, safe="")).decode().strip()
    if not curto.startswith("http"):
        raise RuntimeError(f"is.gd: {curto[:100]}")
    return curto


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--canal")
    a = ap.parse_args()
    print("loja   ", loja_de(a.url), "·", nome_loja(loja_de(a.url)))
    print("id     ", id_produto(a.url))
    print("limpo  ", limpar(a.url))
    print("chave  ", chave(a.url))
    try:
        print("afiliado", *afiliado(a.url, a.canal))
    except SystemExit as e:
        print("afiliado", e)
