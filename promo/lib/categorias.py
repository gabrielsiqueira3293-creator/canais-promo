"""Categorias de tecnologia e o classificador pelo título do produto (português e inglês de loja).

A ordem das regras importa: a primeira que casa vence. Por isso "notebook com RTX 4060" vira notebook (e não
placa de vídeo), "cooler para processador" vira cooler e "mouse pad" vira mousepad antes de mouse.

Uso: python3 promo/lib/categorias.py "Placa de Vídeo Gigabyte RTX 4060 Windforce 8GB"
"""
from __future__ import annotations

import re
import sys
import unicodedata

# id: (nome, emoji, grupo, peso de demanda 0-10)
CATEGORIAS: dict[str, tuple[str, str, str, int]] = {
    "pc-pronto": ("PC montado", "🖥️", "notebook", 7),
    "notebook": ("Notebook", "💻", "notebook", 9),
    "kit-upgrade": ("Kit upgrade", "🧩", "hardware", 8),
    "placa-de-video": ("Placa de vídeo", "🎮", "hardware", 10),
    "processador": ("Processador", "🧠", "hardware", 9),
    "placa-mae": ("Placa-mãe", "🔌", "hardware", 7),
    "memoria-ram": ("Memória RAM", "⚡", "hardware", 8),
    "ssd": ("SSD", "💾", "hardware", 9),
    "hd": ("HD", "🗄️", "hardware", 4),
    "fonte": ("Fonte", "🔋", "hardware", 7),
    "gabinete": ("Gabinete", "🧊", "hardware", 6),
    "cooler": ("Cooler / water cooler", "❄️", "hardware", 6),
    "pasta-termica": ("Pasta térmica", "🧴", "hardware", 3),
    "monitor": ("Monitor", "🖥️", "setup", 9),
    "teclado": ("Teclado", "⌨️", "setup", 8),
    "mouse": ("Mouse", "🖱️", "setup", 8),
    "mousepad": ("Mousepad", "🟫", "setup", 5),
    "headset": ("Headset", "🎧", "setup", 8),
    "microfone": ("Microfone", "🎙️", "setup", 6),
    "webcam": ("Webcam", "📷", "setup", 5),
    "cadeira": ("Cadeira", "🪑", "setup", 7),
    "mesa": ("Mesa", "🪵", "setup", 6),
    "iluminacao": ("Iluminação / LED", "💡", "setup", 5),
    "suporte": ("Suporte e organização", "🦾", "setup", 5),
    "controle": ("Controle / gamepad", "🕹️", "setup", 6),
    "console": ("Console", "🎮", "setup", 7),
    "roteador": ("Rede / roteador", "📶", "acessorios", 5),
    "celular": ("Celular", "📱", "mobile", 9),
    "tablet": ("Tablet", "📲", "mobile", 6),
    "smartwatch": ("Smartwatch", "⌚", "mobile", 6),
    "fone": ("Fone sem fio", "🎵", "mobile", 7),
    "caixa-de-som": ("Caixa de som", "🔊", "mobile", 5),
    "carregador": ("Carregador / cabo / hub", "🔌", "acessorios", 4),
    "pendrive-cartao": ("Pendrive / cartão de memória", "💳", "acessorios", 4),
    "ssd-externo": ("SSD / HD externo", "📦", "acessorios", 5),
    "acessorio": ("Acessório", "🧷", "acessorios", 3),
    "outros": ("Outros", "🛒", "acessorios", 1),
}

# (categoria, padrão que precisa casar, padrão que impede) — em texto sem acento e minúsculo
REGRAS: list[tuple[str, str, str | None]] = [
    # fora do nicho, mas com palavras do nicho no nome ("Smart TV ... Processador AI")
    ("outros", r"\bsmart ?tv\b|\btelevis(or|ao)\b|\btv (led|qled|oled|\d{2})\b|\bstarlink\b|\bgeladeira\b|\bair ?fryer\b|\bfritadeira\b|\bmicro-?ondas\b", r"\b(box|stick|suporte|controle remoto)\b"),
    # acessórios que citam o produto principal no nome
    ("acessorio", r"\b(capa|capinha|pelicula|case protetor|bolsa|mochila|skin|adesivo)\b.*\b(celular|iphone|galaxy|notebook|tablet|ipad|controle)\b|\b(capa|capinha|pelicula)\b", None),
    ("suporte", r"\bsuporte\b|\bbraco articulado\b|\borganizador de cabos?\b|\bstand\b|\bbase (para notebook|refrigerada|com cooler)\b", r"^(monitor|notebook|cadeira|mesa|smartphone|celular|headset|microfone|webcam)\b"),
    ("ssd-externo", r"\b(ssd|hd|disco)\b.*\bexterno\b|\bexterno\b.*\b(ssd|hd)\b|\bportable ssd\b|\bt7 shield\b", None),
    ("pc-pronto", r"\b(pc|computador|desktop) (gamer|completo|montado|pronto)\b|\bcomputador gamer\b|\bpc gamer\b|\bmini pc\b|\bimac\b|\bmac mini\b", r"\b(gabinete|cadeira|mesa|mouse|teclado|headset|fone|monitor|controle|mousepad)\b"),
    ("notebook", r"\bnotebook\b|\blaptop\b|\bmacbook\b|\bchromebook\b|\bultrabook\b", r"\b(mochila|capa|suporte|cooler para|base|carregador|fonte para|bateria para|teclado para|tela para)\b"),
    ("kit-upgrade", r"\bkit (upgrade|processador)\b|\bkit\b.*\b(placa mae|placa-mae)\b.*\b(processador|ryzen|intel|core)\b", None),
    ("cooler", r"\bwater ?cooler\b|\bcooler\b|\bair ?cooler\b|\bfan\b|\bventoinha\b|\bwatercooler\b", r"\bcooler (para|p/) notebook\b|\bbase\b"),
    ("pasta-termica", r"\bpasta termica\b|\bthermal (paste|pad)\b", None),
    ("placa-de-video", r"\bplaca de video\b|\b(geforce|rtx|gtx) ?\d{3,4}\b|\bradeon\b|\brx ?\d{3,4}\b|\barc a\d{3}\b|\barc b\d{3}\b|\bgpu\b", None),
    ("placa-mae", r"\bplaca[ -]mae\b|\bmotherboard\b|\b(b450|b550|b650|b760|b840|b850|a520|a620|h610|h510|x570|x670|x870|z690|z790|z890|b860|h810)\b", None),
    ("processador", r"\bprocessador\b|\bryzen \d\b|\bryzen\b.*\d{4}|\bcore i[3579]\b|\bcore ultra\b|\bi[3579]-\d{4,5}|\bxeon\b|\bathlon\b", None),
    ("memoria-ram", r"\bmemoria (ram|ddr)|\bddr[345]\b|\bmemoria\b.*\b\d+ ?gb\b.*\bmhz\b|\bsodimm\b|\bdimm\b", r"\bcartao\b"),
    ("ssd", r"\bssd\b|\bnvme\b|\bm\.?2\b.*\b(pcie|sata)\b", None),
    ("hd", r"\bhd interno\b|\bhard ?disk\b|\bhdd\b|\bhd \d+ ?tb\b|\bdisco rigido\b", None),
    ("fonte", r"\bfonte\b.*\b(\d{3,4} ?w|80 ?plus|atx|modular)\b|\bpower supply\b|\bpsu\b", r"\bfonte para notebook\b|\bcarregador\b"),
    ("gabinete", r"\bgabinete\b|\bcase (gamer|mid tower|atx)\b|\bmid tower\b", None),
    ("mousepad", r"\bmouse ?pad\b|\bmousepad\b|\bdesk ?pad\b|\bdeskmat\b", None),
    ("mouse", r"\bmouse\b", None),
    ("teclado", r"\bteclado\b|\bkeyboard\b|\bkeycaps?\b|\bswitch(es)? (mecanico|red|blue|brown)\b", None),
    ("headset", r"\bheadset\b|\bheadphone gamer\b|\bfone (gamer|de ouvido gamer|com microfone)\b", None),
    ("microfone", r"\bmicrofone\b|\bmicrophone\b|\bbraco para microfone\b", None),
    ("webcam", r"\bwebcam\b|\bcamera (web|para pc|para live)\b", None),
    ("monitor", r"\bmonitor\b", None),
    ("cadeira", r"\bcadeira\b", None),
    ("mesa", r"\bmesa\b|\bescrivaninha\b|\bdesk (gamer|de escritorio)\b", r"\bmesa digitalizadora\b"),
    ("iluminacao", r"\b(fita|barra|painel|luminaria|lampada|ring light) (de )?led\b|\bfita led\b|\bluz (rgb|led)\b|\bring light\b|\bsmart lamp\b|\bluminaria\b", None),
    ("console", r"\b(playstation|ps5|ps4|xbox series|nintendo switch|steam deck|rog ally|legion go)\b", r"\b(controle|jogo|game para|capa|case|suporte|carregador)\b"),
    ("controle", r"\bcontrole\b|\bgamepad\b|\bjoystick\b|\bdualsense\b", r"\bcontrole remoto\b"),
    ("roteador", r"\broteador\b|\brouter\b|\bmesh\b|\brepetidor\b|\bplaca de rede\b|\badaptador (wi-?fi|wireless)\b|\bswitch \d+ portas\b", None),
    ("smartwatch", r"\bsmartwatch\b|\brelogio inteligente\b|\bsmartband\b|\bapple watch\b|\bgalaxy watch\b|\bmi band\b|\bamazfit\b", None),
    ("tablet", r"\btablet\b|\bipad\b|\bgalaxy tab\b", None),
    ("fone", r"\bfone\b|\bearbuds?\b|\bairpods\b|\bbuds\b|\bheadphone\b|\btws\b", None),
    ("caixa-de-som", r"\bcaixa de som\b|\bspeaker\b|\bsoundbar\b|\bjbl (flip|charge|go|boombox)\b", None),
    ("celular", r"\bsmartphone\b|\bcelular\b|\biphone\b|\bgalaxy [asmz]\d|\bredmi\b|\bpoco\b|\bmoto g\d|\bmotorola edge\b|\bxiaomi \d", r"\b(carregador|cabo|suporte|capa|pelicula|lente)\b"),
    ("carregador", r"\bcarregador\b|\bcabo\b|\bhub usb\b|\bdock\b|\bpower ?bank\b|\bcarregador portatil\b|\badaptador\b|\bfonte para notebook\b", None),
    ("pendrive-cartao", r"\bpen ?drive\b|\bcartao (de memoria|micro ?sd|sd)\b|\bmicro ?sd\b", None),
]

_COMPILADAS = [(c, re.compile(p), re.compile(n) if n else None) for c, p, n in REGRAS]


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[_/|+,;:()\[\]]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def classificar(titulo: str, dica: str | None = None) -> str:
    """Devolve o id da categoria. A dica (categoria vinda da loja) entra no texto, com peso menor."""
    t = normalizar(titulo)
    for cat, pad, nao in _COMPILADAS:
        if pad.search(t) and not (nao and nao.search(t)):
            return cat
    if dica:
        d = normalizar(dica)
        for cat, pad, nao in _COMPILADAS:
            if pad.search(d) and not (nao and nao.search(d)):
                return cat
    return "outros"


def nome(cat: str) -> str:
    return CATEGORIAS.get(cat, CATEGORIAS["outros"])[0]


def emoji(cat: str) -> str:
    return CATEGORIAS.get(cat, CATEGORIAS["outros"])[1]


def grupo(cat: str) -> str:
    return CATEGORIAS.get(cat, CATEGORIAS["outros"])[2]


def demanda(cat: str) -> int:
    return CATEGORIAS.get(cat, CATEGORIAS["outros"])[3]


if __name__ == "__main__":
    for titulo in sys.argv[1:] or ["Placa de Vídeo Gigabyte RTX 4060 8GB"]:
        c = classificar(titulo)
        print(f"{c:16} {emoji(c)}  {titulo}")
