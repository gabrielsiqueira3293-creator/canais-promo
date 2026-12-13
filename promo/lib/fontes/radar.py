"""Radar: canais PÚBLICOS de promoção no Telegram (página t.me/s/<canal>) usados como DICA de oferta.

O que o radar aproveita de cada post: só o link do produto e o preço anunciado. O texto e a imagem do outro canal
nunca são copiados: o produto vai para o nosso banco com o link da loja, a foto da loja, o preço conferido na
loja (quando dá) e, no post, o NOSSO texto e o NOSSO link de afiliado.

Por loja:
  KaBuM! / Terabyte / Pichau  lê a página do produto (preço conferido)
  Mercado Livre               o link curto (meli.la, mercadolivre.com/sec) abre o perfil social do afiliado, que
                              mostra o produto com preço, parcelas e foto (preço conferido)
  Amazon                      só o código do produto (ASIN) e a foto oficial; preço = o anunciado, SEM conferir
                              (as regras de associado não deixam ler a página): conferir no celular antes de postar
  Shopee                      só o código do produto; preço = o anunciado, sem conferir (até a API ser liberada)

Posts de cupom, de convite e sem preço de produto são ignorados.

Uso: python3 promo/lib/fontes/radar.py <canal> [horas]     (mostra as dicas, não grava nada)
"""
from __future__ import annotations

import html as htmlmod
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlsplit

if __package__ in (None, ""):
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))

import links
from fontes import numero, oferta_vazia

BASE = "https://t.me/s/"
# identificação honesta: o radar não se passa por navegador
UA = "canal-promo-radar/1.0"
SALTOS = 5


# ---------------------------------------------------------------- página do canal

def _texto(fragmento: str) -> str:
    t = re.sub(r"<br\s*/?>", "\n", fragmento)
    t = re.sub(r"<[^>]+>", "", t)
    return htmlmod.unescape(t).strip()


def ler_canal_html(pagina: str) -> list[dict]:
    """Posts da página pública do canal: id, data (UTC), texto e links, do mais antigo ao mais novo."""
    posts = []
    for bloco in pagina.split('data-post="')[1:]:
        ident = bloco.split('"', 1)[0]
        m = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', bloco, re.S)
        if not m:
            continue
        corpo = m.group(1)
        quando = re.search(r'<time datetime="([^"]+)"', bloco)
        data = None
        if quando:
            try:
                data = datetime.fromisoformat(quando.group(1)).astimezone(timezone.utc)
            except ValueError:
                pass
        hrefs = [htmlmod.unescape(h) for h in re.findall(r'href="([^"]+)"', corpo)]
        posts.append({
            "id": ident, "numero": int(ident.rsplit("/", 1)[-1]) if ident.rsplit("/", 1)[-1].isdigit() else 0,
            "data": data, "texto": _texto(corpo),
            "links": [h for h in hrefs if h.startswith("http") and "t.me/" not in h],
        })
    return posts


def baixar(url: str, tempo: int = 25) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
    with urllib.request.urlopen(req, timeout=tempo) as r:
        return r.read().decode("utf-8", "replace")


def ler_canal(canal: str, base: str = BASE) -> tuple[str, list[dict]]:
    """Devolve (nome do canal, posts)."""
    pagina = baixar(urljoin(base, canal.lstrip("@")))
    nome = re.search(r'<meta property="og:title" content="([^"]*)"', pagina)
    return htmlmod.unescape(nome.group(1)) if nome else canal, ler_canal_html(pagina)


# ---------------------------------------------------------------- o que interessa no texto

def ignorar(texto: str) -> str | None:
    """Motivo para pular o post, ou None."""
    # "#anuncio" no fim do post é só o aviso de afiliado do outro canal: não serve de filtro
    primeira = next((ln for ln in texto.splitlines() if ln.strip()), "").lower()
    if "cupom" in primeira and not preco_anunciado(texto):
        return "cupom"
    if not preco_anunciado(texto):
        return "sem preço de produto"
    return None


_PRECO = re.compile(r"R\$\s*([\d.]+(?:,\d{1,2})?)")
# linhas com valor de cupom ou de regra ("R$ 20 OFF acima de R$ 99"), não preço de produto
_NAO_PRECO = re.compile(r"\boff\b|acima de|limite|desconto de|cashback|frete", re.I)


def preco_anunciado(texto: str) -> float | None:
    for linha in texto.splitlines():
        if _NAO_PRECO.search(linha):
            continue
        m = _PRECO.search(linha)
        if m:
            v = numero(m.group(1))
            if v and v >= 1:
                return v
    return None


def cupom(texto: str) -> str | None:
    m = re.search(r"(?i:cupom)\s*:?\s*([A-Z0-9]{4,20})\b", texto)
    return m.group(1) if m else None


def nome_produto(texto: str) -> str | None:
    """Nome do produto (primeira linha útil, sem emoji). Só é usado quando a loja não mostra o nome."""
    for linha in texto.splitlines():
        limpa = re.sub(r"^[^\wÀ-ÿ]+", "", linha).strip()
        if len(limpa) >= 8 and not _PRECO.search(limpa) and "http" not in limpa:
            return limpa[:200]
    return None


_LINK_CUPOM = re.compile(r"cupom|resgat|carrinho|\boff\b|ative|alerta|grupo|bot\b", re.I)


def link_produto(texto: str, hrefs: list[str]) -> str:
    """O link do produto entre os do post: pula o de resgatar cupom, de carrinho, de grupo e de bot.
    O link aparece no texto; vale a linha dele ou, se a linha só tem o link, a linha de cima."""
    linhas = [ln.strip() for ln in texto.splitlines()]
    for h in hrefs:
        curto = h.split("?")[0].rstrip("/")
        for i, ln in enumerate(linhas):
            if curto.split("://")[-1] in ln:
                rotulo = ln.replace(curto.split("://")[-1], "").replace("https://", "").strip(" :-")
                if len(re.sub(r"[^\wÀ-ÿ]", "", rotulo)) < 3 and i:
                    rotulo = linhas[i - 1] if linhas[i - 1] else (linhas[i - 2] if i > 1 else "")
                if not _LINK_CUPOM.search(rotulo):
                    return h
                break
    return hrefs[0]


# ---------------------------------------------------------------- link curto → produto

class _SemSeguir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # noqa: D401 — devolve None: o radar segue um salto por vez
        return None


_abrir = urllib.request.build_opener(_SemSeguir).open


def resolver(url: str, tempo: int = 20) -> tuple[str, str | None]:
    """Segue o link curto salto a salto e para na loja. Devolve (url final, html da última página lida ou None).
    Página de loja conhecida (Amazon, KaBuM!...) não é baixada aqui: quem decide o que ler é produto()."""
    pagina = None
    for _ in range(SALTOS):
        loja = links.loja_de(url)
        if loja in links.LOJAS and not links.encurtado(url):
            return url, None
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with _abrir(req, timeout=tempo) as r:
                pagina = r.read().decode("utf-8", "replace")
                return r.geturl(), pagina
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urljoin(url, e.headers["Location"])
                continue
            raise
    return url, pagina


def _ml_social(pagina: str) -> dict | None:
    """Perfil social do afiliado no Mercado Livre: o primeiro cartão é o produto do link."""
    alvo = re.search(r'"trigger":\{[^}]*"(?:product_id|item_id)":"(MLB\d+)"', pagina)
    marca = 'class="poly-card '
    inicio = pagina.find(marca)
    if alvo:
        achou = pagina.find(alvo.group(1), max(inicio, 0))
        if achou > 0:
            inicio = pagina.rfind(marca, 0, achou)
    if inicio < 0:
        return None
    cartao = pagina[inicio:inicio + 8000]
    link = re.search(r'href="(https://(?:www\.|produto\.)?mercadolivre\.com\.br/[^"#]*?(?:/p/MLB\d+|MLB-?\d+)[^"#]*)', cartao)
    titulo = re.search(r'class="poly-component__title[^"]*"[^>]*>([^<]+)', cartao)
    if not link or not titulo:
        return None
    atual = cartao[cartao.find("poly-price__current"):] if "poly-price__current" in cartao else cartao
    inteiro = re.search(r"andes-money-amount__fraction[^>]*>([\d.]+)<", atual)
    centavos = re.search(r"andes-money-amount__cents[^>]*>(\d+)<", atual[:600])
    preco = numero(inteiro.group(1)) if inteiro else None
    if preco is not None and centavos:
        preco += int(centavos.group(1)) / 100
    img = re.search(r'<img[^>]+src="(https://http2\.mlstatic\.com/[^"]+)"', cartao)
    imagem = None
    if img:
        imagem = re.sub(r"D_Q_NP_", "D_NQ_NP_", img.group(1))
        imagem = re.sub(r"-[A-Z]\.webp$", "-F.jpg", imagem)
    parcelas = None
    m = re.search(r'poly-price__installments[^>]*>(.*?)</span>\s*</div>', cartao, re.S)
    if m:
        parcelas = re.sub(r"\s+", " ", _texto(m.group(1))).replace("R$ ", "R$ ").strip() or None
        if parcelas and not re.match(r"^\d{1,2}x", parcelas):
            parcelas = None
        if parcelas:
            parcelas = re.sub(r"^(\d{1,2})x\s*(?:de\s*)?R\$\s*", r"\1x de R$ ", parcelas)
    return oferta_vazia(url=htmlmod.unescape(link.group(1)).split("?")[0], loja="mercadolivre",
                        titulo=htmlmod.unescape(titulo.group(1)).strip(), preco=preco, imagem=imagem,
                        parcelas=parcelas)


def produto(url_final: str, pagina: str | None, texto: str) -> tuple[dict | None, bool, str]:
    """Monta a oferta do produto apontado. Devolve (oferta ou None, preço conferido?, observação)."""
    loja = links.loja_de(url_final)
    nome = nome_produto(texto)
    anunciado = preco_anunciado(texto)
    if loja == "mercadolivre":
        if pagina is None or "/social/" not in url_final:
            try:
                url_final, pagina = resolver(url_final) if links.encurtado(url_final) else (url_final, baixar(url_final))
            except Exception as e:  # noqa: BLE001
                return None, False, f"Mercado Livre não abriu: {e}"
        of = _ml_social(pagina or "")
        if not of:
            return None, False, "Mercado Livre: não achei o produto na página"
        return of, of.get("preco") is not None, ""
    if loja == "amazon":
        asin = links.id_produto(url_final, "amazon")
        if not asin or not nome:
            return None, False, "Amazon sem código de produto"
        return oferta_vazia(url=f"https://www.amazon.com.br/dp/{asin}", loja="amazon", titulo=nome, preco=anunciado,
                            imagem=f"https://m.media-amazon.com/images/P/{asin}.01._SCLZZZZZZZ_.jpg"), False, \
            "Amazon: preço anunciado, confira na Amazon antes de postar"
    if loja == "shopee":
        m = re.search(r"shopee\.com\.br/(?:[^/?]+/)?(\d{5,})/(\d{5,})", url_final) or \
            re.search(r"-i\.(\d+)\.(\d+)", url_final)
        if not m or not nome:
            return None, False, "Shopee sem código de produto"
        return oferta_vazia(url=f"https://shopee.com.br/product/{m.group(1)}/{m.group(2)}", loja="shopee",
                            titulo=nome, preco=anunciado), False, "Shopee: preço anunciado, sem conferir"
    # KaBuM!, Terabyte, Pichau e qualquer loja com página legível
    from fontes import pagina as pag
    try:
        of = pag.ler_html(pagina, url_final) if pagina else pag.ler(url_final)
    except Exception as e:  # noqa: BLE001
        return None, False, f"{links.nome_loja(loja)} não abriu: {e}"
    if not of.get("titulo") and nome:
        of["titulo"] = nome
    return of, bool(of.get("preco") or of.get("preco_pix")), ""


def dicas(canal: str, horas: float = 6, depois_de: int = 0, base: str = BASE,
          agora: datetime | None = None) -> tuple[str, list[dict], dict]:
    """Lê o canal e devolve (nome, dicas, contagem dos pulados). Cada dica: post, link, preço anunciado, cupom."""
    nome, posts = ler_canal(canal, base)
    agora = agora or datetime.now(timezone.utc)
    corte = agora - timedelta(hours=horas)
    saida, pulados = [], {}
    for p in posts:
        if p["numero"] <= depois_de or (p["data"] and p["data"] < corte):
            continue
        motivo = ignorar(p["texto"])
        if not motivo and not p["links"]:
            motivo = "sem link"
        if motivo:
            pulados[motivo] = pulados.get(motivo, 0) + 1
            continue
        saida.append({"post": p["id"], "numero": p["numero"], "data": p["data"],
                      "link": link_produto(p["texto"], p["links"]), "links": p["links"], "texto": p["texto"],
                      "preco_anunciado": preco_anunciado(p["texto"]), "cupom": cupom(p["texto"])})
    return nome, saida, pulados


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    nome, ds, pul = dicas(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 24)
    print(f"{nome}: {len(ds)} dicas; pulados: {pul}")
    for d in ds:
        print(f"- {d['post']}  R$ {d['preco_anunciado']}  cupom={d['cupom']}  {d['link']}")
