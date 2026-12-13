"""Caminhos, configuração e chaves do canal-promo.

Tudo mora em promo/ (ou na pasta de PROMO_DIR):
  promo/config/canais.json   os canais (nome, categorias, rodadas, cota, identidade, subid)
  promo/config/lojas.json    contas de afiliado por loja (tag, id, modo de link) — sem segredos
  promo/config/regras.json   regras da curadoria (nota mínima, janelas de preço, repetição)
  promo/.env                 chaves de API (SHOPEE_APP_ID, TELEGRAM_BOT_TOKEN...) — nunca vai para o git
  promo/dados/promo.db       banco SQLite: produtos, histórico de preço, ofertas, posts, vendas
  promo/fila/AAAA-MM-DD/     a fila do dia: painel.html, posts.json, imagens e cartões
"""
from __future__ import annotations

import json
import os
from pathlib import Path

LIB = Path(__file__).resolve().parent
MODELOS = LIB.parent / "modelos"


def base() -> Path:
    return Path(os.environ.get("PROMO_DIR") or (Path.cwd() / "promo")).resolve()


def caminho(*partes: str) -> Path:
    return base().joinpath(*partes)


def ler_json(nome: str, padrao=None):
    arq = caminho("config", nome)
    if not arq.exists():
        if padrao is not None:
            return padrao
        raise SystemExit(f"Falta promo/config/{nome}. Rode: python3 promo/lib/promo.py iniciar")
    return json.loads(arq.read_text(encoding="utf-8"))


def gravar_json(nome: str, dados) -> Path:
    arq = caminho("config", nome)
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return arq


def canais() -> list[dict]:
    return [c for c in ler_json("canais.json")["canais"] if c.get("ativo", True)]


def canal(cid: str) -> dict:
    for c in ler_json("canais.json")["canais"]:
        if c["id"] == cid:
            return c
    raise SystemExit(f"Canal '{cid}' não existe em promo/config/canais.json")


def lojas() -> dict:
    return ler_json("lojas.json", {"lojas": {}})["lojas"]


REGRAS_PADRAO = {
    "nota_minima_padrao": 55,
    "janela_curta_dias": 30,
    "janela_longa_dias": 90,
    "dias_sem_repetir_no_canal": 3,
    "queda_extra_para_repetir": 0.05,
    "max_canais_por_oferta": 2,
    "riscado_exige_historico_dias": 7,
    "desconfiar_preco_de_acima": 1.30,
    "validade_oferta_horas": 12,
    "encurtador": "isgd",
    "preco_minimo_por_canal": {},
    # sem link de afiliado: "pular" o post, deixar o "espaco" para colar o link à mão, ou usar o link normal da
    # "loja" (sem comissão: serve para o canal crescer enquanto a conta de afiliado não sai)
    "link_faltando": "pular",
}


def regras() -> dict:
    r = dict(REGRAS_PADRAO)
    r.update(ler_json("regras.json", {}))
    return r


def env(chave: str, padrao: str | None = None) -> str | None:
    """Lê do ambiente e, se não houver, de promo/.env (KEY=valor por linha)."""
    if os.environ.get(chave):
        return os.environ[chave]
    arq = caminho(".env")
    if arq.exists():
        for linha in arq.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            k, v = linha.split("=", 1)
            if k.strip() == chave:
                return v.strip().strip('"').strip("'")
    return padrao
