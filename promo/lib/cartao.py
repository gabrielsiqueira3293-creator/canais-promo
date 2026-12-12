"""Imagem do post. Estilo "original" (padrão): a foto do site da loja, sem edição. "foto": a foto centralizada num
quadrado branco. "cartao": cartão
1080×1080 com a identidade do canal (foto do produto, selo, nome, preço e loja).

Precisa de Pillow (pip install pillow). Sem Pillow, o post usa a foto original do produto.
A foto do produto é baixada da loja; se falhar, o cartão sai com o nome da categoria no lugar.

Uso (teste): python3 promo/lib/cartao.py --titulo "RTX 4060 8GB" --preco 1899 --riscado 2399 --saida teste.png
"""
from __future__ import annotations

import io
from pathlib import Path

import categorias
import config
from posts import brl, titulo_curto

FONTES = config.MODELOS / "fontes"
L = 1080


def _fonte(peso: str, tamanho: int):
    from PIL import ImageFont
    arq = FONTES / {"regular": "Inter-Regular.otf", "bold": "Inter-Bold.otf", "black": "Inter-Black.otf"}[peso]
    try:
        return ImageFont.truetype(str(arq), tamanho)
    except OSError:
        return ImageFont.load_default()


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _quebrar(draw, texto: str, fonte, largura: int, max_linhas: int) -> list[str]:
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if draw.textlength(teste, font=fonte) <= largura:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
        if len(linhas) == max_linhas:
            break
    if atual and len(linhas) < max_linhas:
        linhas.append(atual)
    if len(linhas) == max_linhas and " ".join(linhas) != texto:
        while draw.textlength(linhas[-1] + "…", font=fonte) > largura and " " in linhas[-1]:
            linhas[-1] = linhas[-1].rsplit(" ", 1)[0]
        linhas[-1] += "…"
    return linhas


def baixar_imagem(url: str | None):
    if not url:
        return None
    from PIL import Image
    try:
        if url.startswith(("http://", "https://")):
            from fontes import baixar
            bruto = baixar(url, tempo=20)
        else:
            bruto = Path(url).read_bytes()
        img = Image.open(io.BytesIO(bruto))
        img.load()
        return img.convert("RGBA")
    except Exception:  # noqa: BLE001 — imagem quebrada não derruba o post
        return None


def original(dados: dict, saida: Path) -> Path | None:
    """Imagem do post no estilo "original" (padrão): a foto do produto exatamente como está no site da loja, o mesmo
    arquivo, sem margem, recorte nem redimensionamento. Só converte para JPEG se a loja servir um formato que o
    WhatsApp não manda como foto (WebP, AVIF...). `saida` define a pasta e o nome; a extensão segue o arquivo."""
    url = dados.get("imagem")
    if not url:
        return None
    try:
        if url.startswith(("http://", "https://")):
            from fontes import baixar
            bruto = baixar(url, tempo=20)
        else:
            bruto = Path(url).read_bytes()
    except Exception:  # noqa: BLE001 — sem foto, o post usa o cartão
        return None
    saida.parent.mkdir(parents=True, exist_ok=True)
    if bruto[:3] == b"\xff\xd8\xff":
        destino = saida.with_suffix(".jpg")
    elif bruto[:8] == b"\x89PNG\r\n\x1a\n":
        destino = saida.with_suffix(".png")
    else:
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(bruto))
            img.load()
        except Exception:  # noqa: BLE001 — não é imagem (página de bloqueio, por exemplo)
            return None
        destino = saida.with_suffix(".jpg")
        img.convert("RGB").save(destino, quality=95)
        return destino
    destino.write_bytes(bruto)
    return destino


def foto(dados: dict, saida: Path, lado: int = L) -> Path | None:
    """Imagem do post no estilo "foto": só a foto do produto, inteira, centralizada num quadrado branco (sem moldura,
    sem texto). É o que ocupa a tela toda no WhatsApp; preço e nome vão na legenda."""
    try:
        from PIL import Image
    except ImportError:
        return None
    img = baixar_imagem(dados.get("imagem"))
    if img is None:
        return None
    margem = int(lado * 0.04)
    escala = min((lado - 2 * margem) / img.width, (lado - 2 * margem) / img.height)
    img = img.resize((max(1, round(img.width * escala)), max(1, round(img.height * escala))), Image.LANCZOS)
    fundo = Image.new("RGB", (lado, lado), (255, 255, 255))
    fundo.paste(img, ((lado - img.width) // 2, (lado - img.height) // 2), img)
    saida.parent.mkdir(parents=True, exist_ok=True)
    fundo.save(saida, quality=92)
    return saida


def gerar(dados: dict, canal: dict, saida: Path) -> Path | None:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    cor = _hex(canal.get("cor", "#111827"))
    destaque = _hex(canal.get("cor_destaque", "#FACC15"))
    img = Image.new("RGB", (L, L), cor)
    d = ImageDraw.Draw(img)

    # área branca da foto
    caixa = (60, 150, L - 60, 690)
    d.rounded_rectangle(caixa, radius=36, fill=(255, 255, 255))
    foto = baixar_imagem(dados.get("imagem"))
    if foto:
        foto.thumbnail((caixa[2] - caixa[0] - 80, caixa[3] - caixa[1] - 60))
        x = caixa[0] + (caixa[2] - caixa[0] - foto.width) // 2
        y = caixa[1] + (caixa[3] - caixa[1] - foto.height) // 2
        img.paste(foto, (x, y), foto)
    else:
        f = _fonte("black", 64)
        txt = categorias.nome(dados.get("categoria", "outros")).upper()
        w = d.textlength(txt, font=f)
        d.text(((L - w) / 2, (caixa[1] + caixa[3]) / 2 - 40), txt, font=f, fill=cor)

    # topo: selo à direita e nome do canal no espaço que sobra (a fonte diminui até caber)
    selo = dados.get("selo")
    largura_selo = 0
    if selo:
        fs = _fonte("black", 34)
        texto = selo.upper()
        w = d.textlength(texto, font=fs)
        largura_selo = w + 48
        d.rounded_rectangle((L - 60 - largura_selo, 46, L - 60, 106), radius=30, fill=destaque)
        d.text((L - 60 - w - 24, 56), texto, font=fs, fill=cor)
    nome_canal = canal.get("nome", "").upper()
    espaco = L - 120 - largura_selo - (30 if selo else 0)
    tam = 44
    while tam > 22 and d.textlength(nome_canal, font=_fonte("black", tam)) > espaco:
        tam -= 2
    d.text((60, 76 - tam // 2 - 6), nome_canal, font=_fonte("black", tam), fill=(255, 255, 255))

    # nome do produto
    ft = _fonte("bold", 46)
    nome = dados.get("titulo_curto") or titulo_curto(dados.get("titulo", ""), 64)
    y = 722
    for linha in _quebrar(d, nome, ft, L - 120, 2):
        d.text((60, y), linha, font=ft, fill=(255, 255, 255))
        y += 58

    # preço
    y = max(y + 18, 860)
    if dados.get("riscado") and dados["riscado"] > dados["preco"] * 1.02:
        fr = _fonte("regular", 40)
        tr = brl(dados["riscado"])
        d.text((60, y), tr, font=fr, fill=(220, 220, 220))
        w = d.textlength(tr, font=fr)
        d.line((60, y + 26, 60 + w, y + 26), fill=(220, 220, 220), width=4)
        y += 52
    fp = _fonte("black", 104)
    d.text((56, y - 10), brl(dados["preco"]), font=fp, fill=destaque)

    # loja
    from links import nome_loja
    fl = _fonte("bold", 34)
    loja = nome_loja(dados.get("loja", ""))
    w = d.textlength(loja, font=fl)
    d.text((L - 60 - w, L - 78), loja, font=fl, fill=(255, 255, 255))

    saida.parent.mkdir(parents=True, exist_ok=True)
    img.save(saida, "PNG", optimize=True)
    return saida


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--titulo", required=True)
    ap.add_argument("--preco", type=float, required=True)
    ap.add_argument("--riscado", type=float)
    ap.add_argument("--selo")
    ap.add_argument("--imagem")
    ap.add_argument("--loja", default="kabum")
    ap.add_argument("--categoria")
    ap.add_argument("--cor", default="#111827")
    ap.add_argument("--canal", default="Canal de Ofertas")
    ap.add_argument("--saida", default="cartao-teste.png")
    a = ap.parse_args()
    cat = a.categoria or categorias.classificar(a.titulo)
    r = gerar({"titulo": a.titulo, "preco": a.preco, "riscado": a.riscado, "selo": a.selo, "imagem": a.imagem,
               "loja": a.loja, "categoria": cat}, {"nome": a.canal, "cor": a.cor}, Path(a.saida))
    print(r or "Pillow não instalado (pip install pillow)")
