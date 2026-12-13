"""Banco SQLite do canal-promo (promo/dados/promo.db). Só biblioteca padrão.

produtos   um item de uma loja (chave = loja:id), com o link de afiliado e a categoria
precos     cada preço visto do produto (é daqui que sai o "menor preço em 90 dias")
ofertas    um preço candidato a post, com a nota da curadoria e o motivo
posts      um post de um canal numa rodada (fila → postado / pulado / expirado)
vendas     vendas importadas dos relatórios das lojas (com o canal pelo subid)
seguidores número de seguidores de cada canal ao longo do tempo
"""
from __future__ import annotations

import json
import os
import sqlite3
import statistics
from datetime import datetime, timedelta

import config

ESQUEMA = """
CREATE TABLE IF NOT EXISTS produtos (
  id INTEGER PRIMARY KEY,
  chave TEXT UNIQUE NOT NULL,
  loja TEXT NOT NULL,
  url TEXT NOT NULL,
  url_afiliado TEXT,
  titulo TEXT NOT NULL,
  marca TEXT,
  categoria TEXT,
  imagem TEXT,
  vendedor TEXT,
  vigiar INTEGER DEFAULT 0,
  preco_alvo REAL,
  criado TEXT NOT NULL,
  atualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS precos (
  id INTEGER PRIMARY KEY,
  produto_id INTEGER NOT NULL REFERENCES produtos(id),
  preco REAL NOT NULL,
  preco_de REAL,
  disponivel INTEGER DEFAULT 1,
  fonte TEXT,
  data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS precos_produto ON precos(produto_id, data);
CREATE TABLE IF NOT EXISTS ofertas (
  id INTEGER PRIMARY KEY,
  produto_id INTEGER NOT NULL REFERENCES produtos(id),
  preco REAL NOT NULL,
  preco_de_loja REAL,
  preco_pix REAL,
  preco_normal REAL,
  preco_normal_fonte TEXT,
  parcelas TEXT,
  cupom TEXT,
  frete_gratis INTEGER DEFAULT 0,
  comissao_pct REAL,
  fonte TEXT,
  coletada TEXT NOT NULL,
  expira TEXT,
  nota REAL,
  motivo TEXT,
  canais TEXT,
  extra TEXT,
  status TEXT DEFAULT 'nova'
);
CREATE INDEX IF NOT EXISTS ofertas_status ON ofertas(status);
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY,
  oferta_id INTEGER REFERENCES ofertas(id),
  produto_id INTEGER NOT NULL REFERENCES produtos(id),
  canal TEXT NOT NULL,
  rodada TEXT NOT NULL,
  titulo TEXT,
  gancho TEXT,
  texto TEXT NOT NULL,
  imagem TEXT,
  status TEXT DEFAULT 'fila',
  postado_em TEXT,
  envio TEXT,
  msg_id TEXT
);
CREATE INDEX IF NOT EXISTS posts_canal ON posts(canal, rodada);
CREATE TABLE IF NOT EXISTS vendas (
  id INTEGER PRIMARY KEY,
  data TEXT,
  loja TEXT,
  canal TEXT,
  subid TEXT,
  pedido TEXT,
  produto TEXT,
  valor REAL,
  comissao REAL,
  status TEXT,
  origem TEXT,
  UNIQUE(loja, pedido, produto)
);
CREATE TABLE IF NOT EXISTS links (
  produto_id INTEGER NOT NULL,
  canal TEXT NOT NULL,
  url TEXT NOT NULL,
  criado TEXT NOT NULL,
  PRIMARY KEY (produto_id, canal)
);
CREATE TABLE IF NOT EXISTS seguidores (
  canal TEXT NOT NULL,
  data TEXT NOT NULL,
  numero INTEGER NOT NULL,
  PRIMARY KEY (canal, data)
);
"""

# PROMO_AGORA="2026-12-01 18:00:00" fixa a hora (o teste usa para simular dias de histórico)
_AGORA = datetime.fromisoformat(os.environ["PROMO_AGORA"]) if os.environ.get("PROMO_AGORA") else None


def hoje() -> str:
    return agora().date().isoformat()


def agora() -> datetime:
    return _AGORA or datetime.now().replace(microsecond=0)


def iso(d: datetime | None = None) -> str:
    return (d or agora()).isoformat(sep=" ", timespec="seconds")


def conectar() -> sqlite3.Connection:
    arq = config.caminho("dados", "promo.db")
    arq.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(arq)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def upsert_produto(con: sqlite3.Connection, p: dict) -> int:
    """Cria ou atualiza o produto pela chave. Campos vazios não apagam o que já existe."""
    agora_s = iso()
    linha = con.execute("SELECT * FROM produtos WHERE chave = ?", (p["chave"],)).fetchone()
    campos = ["loja", "url", "url_afiliado", "titulo", "marca", "categoria", "imagem", "vendedor"]
    if linha is None:
        con.execute(
            "INSERT INTO produtos (chave, loja, url, url_afiliado, titulo, marca, categoria, imagem, vendedor,"
            " vigiar, preco_alvo, criado, atualizado) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (p["chave"], *[p.get(c) for c in campos], int(bool(p.get("vigiar"))), p.get("preco_alvo"), agora_s, agora_s),
        )
        return con.execute("SELECT id FROM produtos WHERE chave = ?", (p["chave"],)).fetchone()[0]
    novos = {c: p[c] for c in campos if p.get(c)}
    if p.get("vigiar"):
        novos["vigiar"] = 1
    if p.get("preco_alvo"):
        novos["preco_alvo"] = p["preco_alvo"]
    novos["atualizado"] = agora_s
    con.execute(f"UPDATE produtos SET {', '.join(f'{k} = ?' for k in novos)} WHERE id = ?", (*novos.values(), linha["id"]))
    return linha["id"]


def registrar_preco(con, produto_id: int, preco: float, preco_de: float | None = None, fonte: str = "",
                    disponivel: bool = True, janela_horas: float = 1) -> None:
    """Grava o preço visto. Não repete o mesmo preço do mesmo produto dentro da janela (1 hora; nas varreduras de
    categoria, 20 horas: um registro por dia enquanto o preço não muda, para o banco não inchar)."""
    ult = con.execute("SELECT preco, data FROM precos WHERE produto_id = ? ORDER BY data DESC LIMIT 1",
                      (produto_id,)).fetchone()
    if ult and abs(ult["preco"] - preco) < 0.005 and \
            datetime.fromisoformat(ult["data"]) > agora() - timedelta(hours=janela_horas):
        return
    con.execute("INSERT INTO precos (produto_id, preco, preco_de, disponivel, fonte, data) VALUES (?,?,?,?,?,?)",
                (produto_id, round(preco, 2), preco_de, int(disponivel), fonte, iso()))


def estatisticas(con, produto_id: int, dias: int, antes_de: datetime | None = None) -> dict:
    """Preços do produto na janela [hoje - dias, antes_de). Por padrão exclui as últimas 6 horas,
    para o preço que está sendo avaliado agora não entrar na própria comparação."""
    fim = antes_de or (agora() - timedelta(hours=6))
    ini = agora() - timedelta(days=dias)
    linhas = con.execute(
        "SELECT preco, data FROM precos WHERE produto_id = ? AND disponivel = 1 AND data >= ? AND data < ? ORDER BY data",
        (produto_id, iso(ini), iso(fim)),
    ).fetchall()
    valores = [l["preco"] for l in linhas]
    primeiro = con.execute("SELECT MIN(data) FROM precos WHERE produto_id = ?", (produto_id,)).fetchone()[0]
    dias_hist = (agora() - datetime.fromisoformat(primeiro)).days if primeiro else 0
    if not valores:
        return {"n": 0, "dias_historico": dias_hist}
    return {
        "n": len(valores),
        "min": min(valores),
        "max": max(valores),
        "mediana": statistics.median(valores),
        "dias_historico": dias_hist,
    }


def ultimo_post(con, produto_id: int, canal: str | None = None):
    sql = "SELECT p.*, o.preco FROM posts p LEFT JOIN ofertas o ON o.id = p.oferta_id WHERE p.produto_id = ? AND p.status IN ('fila','postado')"
    args: list = [produto_id]
    if canal:
        sql += " AND p.canal = ?"
        args.append(canal)
    return con.execute(sql + " ORDER BY p.rodada DESC LIMIT 1", args).fetchone()


def js(v) -> str:
    return json.dumps(v, ensure_ascii=False)
