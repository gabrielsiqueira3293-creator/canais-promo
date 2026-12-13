#!/usr/bin/env python3
"""canal-promo · comando único dos canais de promoção (semiautomático).

Rotina do dia:   python3 promo/lib/promo.py dia            (coletar → curar → montar fila → painel)
Antes de postar: python3 promo/lib/promo.py conferir --rodada 18:00
Depois:          python3 promo/lib/promo.py postado 12 13 14 [--pulados 15]

Comandos
  iniciar [--forcar]               cria promo/ com os modelos de canais, lojas, regras e fontes
  verificar                        o que falta configurar (IDs de afiliado, links dos canais, chaves)
  canais                           lista os canais e o que cada um aceita
  add <url> [--preco --de --pix --parcelas --cupom --frete --link --titulo --imagem --categoria --vigiar --alvo
             --normal 2399 --normal-fonte "histórico do Zoom, 90 dias"]
  importar <arquivo.csv>           ofertas de uma planilha (colunas: url, titulo, preco, preco_de, cupom, link_afiliado...)
  vigiar <url> [--alvo 1500]       acompanha o preço do produto todo dia (lojas sem API: KaBuM!, Terabyte, Pichau...)
  vigiados                         lista os produtos vigiados com o menor preço visto
  coletar [--so apis|listas|radar|vigiados]   roda as fontes: APIs, varredura da KaBuM!, radar do Telegram e vigiados
  curar [--todas]                  dá nota às ofertas novas e escolhe os canais
  ofertas [--status aprovada]      lista as ofertas
  aprovar <id> [--canal X ...]     força uma oferta para um canal (curadoria manual)
  descartar <id> [...]
  fila [--dia AAAA-MM-DD] [--refazer]   distribui nas rodadas, escreve os posts, cartões e o painel
  ganchos exportar|aplicar <arq>   o Claude escreve título curto e gancho de cada post em lote
  reescrever <post> [--gancho --titulo]
  conferir [--rodada HH:MM] [--post ids]   relê os preços da fila antes de postar
  painel [--dia]                   refaz o painel
  postado <ids...> [--pulados ids...]
  telegram espelho|celular|descobrir-chat [--rodada HH:MM]
  whatsapp enviar|teste [--rodada HH:MM] [--canal X]   (fase 2, só com envio.json → modo automatico)
  vendas importar <csv> --loja X
  seguidores <canal> <numero>
  relatorio [--dias 7]
  status                           resumo de hoje
  dia [--sem-coleta]               rotina completa do dia
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import categorias  # noqa: E402
import coleta  # noqa: E402
import config  # noqa: E402
import curadoria  # noqa: E402
import db  # noqa: E402
import fila  # noqa: E402
import links  # noqa: E402
import metricas  # noqa: E402
from fontes import numero, oferta_vazia  # noqa: E402
from posts import brl  # noqa: E402

ARQUIVOS_CONFIG = ["canais.json", "lojas.json", "regras.json", "fontes.json", "envio.json"]


def cmd_iniciar(a) -> None:
    base = config.base()
    for sub in ("config", "dados", "fila", "relatorios", "importar"):
        (base / sub).mkdir(parents=True, exist_ok=True)
    for nome in ARQUIVOS_CONFIG:
        destino = base / "config" / nome
        if destino.exists() and not a.forcar:
            print(f"mantido   config/{nome}")
            continue
        shutil.copy(config.MODELOS / "config" / nome, destino)
        print(f"criado    config/{nome}")
    env = base / ".env"
    if not env.exists():
        shutil.copy(config.MODELOS / "env.exemplo", env)
        print("criado    .env (chaves: preencha só o que for usar)")
    gi = base / ".gitignore"
    if not gi.exists():
        gi.write_text(".env\ndados/\nfila/\nrelatorios/\nimportar/\n", encoding="utf-8")
    db.conectar().close()
    print(f"\nPronto em {base}. Próximo passo: promo.py verificar")


def cmd_verificar(a) -> None:
    problemas, ok = [], []
    canais = config.ler_json("canais.json")["canais"]
    for c in canais:
        if not c.get("ativo", True):
            continue
        if not c.get("link"):
            problemas.append(f"canal {c['id']}: falta o link do canal no WhatsApp (\"link\")")
        if "SEU_" in json.dumps(c).upper():
            problemas.append(f"canal {c['id']}: ainda tem texto de modelo (SEU...)")
    ativas = []
    for loja, cfg in config.lojas().items():
        if not cfg.get("ativo", True):
            continue
        faltando = []
        if "SEU_" in json.dumps(cfg).upper():
            faltando.append(f"loja {loja}: preencha o ID de afiliado em lojas.json (modo {cfg.get('modo')})")
        if cfg.get("modo") == "api":
            for k in {"shopee": ["SHOPEE_APP_ID", "SHOPEE_SECRET"],
                      "aliexpress": ["ALIEXPRESS_APP_KEY", "ALIEXPRESS_APP_SECRET"]}.get(loja, []):
                if not config.env(k):
                    faltando.append(f"loja {loja}: falta {k} em promo/.env")
        if faltando:
            problemas += faltando
        else:
            ok.append(f"loja {loja}: {cfg.get('modo')}")
            ativas.append(loja)
    if any(c.get("telegram", {}).get("chat_id") for c in canais) and not config.env("TELEGRAM_BOT_TOKEN"):
        problemas.append("Telegram: há canal com chat_id mas falta TELEGRAM_BOT_TOKEN em promo/.env")
    try:
        import PIL  # noqa: F401
        ok.append("Pillow instalado: cartões das ofertas ligados")
    except ImportError:
        problemas.append("Pillow não instalado (pip install pillow): sem cartão, o post usa a foto da loja")
    print("OK\n  " + "\n  ".join(ok) if ok else "")
    print(("\nFALTA\n  " + "\n  ".join(problemas)) if problemas else "\nNada faltando.")
    print(f"\nLojas prontas para gerar link: {', '.join(ativas) or 'nenhuma'}")


def cmd_canais(a) -> None:
    for c in config.ler_json("canais.json")["canais"]:
        cota = sum((c.get("rodadas") or {}).values())
        cats = ", ".join(c.get("categorias", [])) or "—"
        print(f"{'●' if c.get('ativo', True) else '○'} {c['id']:16} {c.get('nome', ''):28} nota≥{c.get('nota_minima', '-')}"
              f"  {cota} posts/dia  [{c.get('tipo', 'nicho')}]")
        print(f"    categorias: {cats}" + (f" · grupos: {', '.join(c['grupos'])}" if c.get("grupos") else ""))


def _salvar_oferta(con, of: dict, vigiar=False, alvo=None, categoria=None) -> None:
    pid, oid = coleta.registrar(con, of, vigiar=vigiar, preco_alvo=alvo, categoria=categoria)
    con.commit()
    p = con.execute("SELECT * FROM produtos WHERE id = ?", (pid,)).fetchone()
    e90 = db.estatisticas(con, pid, 90, antes_de=db.agora())
    print(f"produto #{pid} [{p['categoria']}] {p['titulo'][:70]}")
    if of.get("preco"):
        print(f"  preço {brl(of.get('preco_pix') or of['preco'])} · {e90['n']} preços no histórico"
              + (f" · menor {brl(e90['min'])}" if e90["n"] else ""))
    print(f"  oferta #{oid} aberta para a curadoria" if oid else "  (sem oferta: sem preço ou indisponível)")


def cmd_add(a) -> None:
    con = db.conectar()
    of = oferta_vazia(url=a.url, titulo=a.titulo, preco=a.preco, preco_de=a.de, preco_pix=a.pix, parcelas=a.parcelas,
                      cupom=a.cupom, frete_gratis=a.frete, url_afiliado=a.link, imagem=a.imagem, fonte="manual",
                      preco_normal=a.normal, preco_normal_fonte=a.normal_fonte)
    if not of["preco"] or not of["titulo"]:
        try:
            of = coleta.completar_pela_pagina(of)
        except Exception as e:  # noqa: BLE001
            raise SystemExit(f"Não li a página ({e}). Passe --titulo e --preco.")
    _salvar_oferta(con, of, vigiar=a.vigiar, alvo=a.alvo, categoria=a.categoria)


def cmd_importar(a) -> None:
    con = db.conectar()
    linhas = coleta.ler_csv(Path(a.arquivo))
    n = erros = 0
    for l in linhas:
        try:
            of = l["of"]
            if not of.get("titulo") or not of.get("preco"):
                of = coleta.completar_pela_pagina(of)
            coleta.registrar(con, of, vigiar=l["vigiar"], preco_alvo=l["preco_alvo"], categoria=of.get("categoria"))
            n += 1
        except Exception as e:  # noqa: BLE001
            erros += 1
            print(f"  ! {l['of']['url'][:70]}: {e}")
    con.commit()
    print(f"{n} ofertas importadas de {Path(a.arquivo).name}" + (f", {erros} com erro" if erros else ""))


def cmd_vigiar(a) -> None:
    con = db.conectar()
    of = oferta_vazia(url=a.url, titulo=a.titulo, preco=a.preco, fonte="manual")
    if not of["preco"] or not of["titulo"]:
        try:
            of = coleta.completar_pela_pagina(of)
        except Exception as e:  # noqa: BLE001
            if not a.titulo:
                raise SystemExit(f"Não li a página ({e}). Passe --titulo (e --preco se souber).")
    _salvar_oferta(con, of, vigiar=True, alvo=a.alvo, categoria=a.categoria)


def cmd_vigiados(a) -> None:
    con = db.conectar()
    for p in con.execute("SELECT * FROM produtos WHERE vigiar = 1 ORDER BY categoria, titulo"):
        e = db.estatisticas(con, p["id"], 90, antes_de=db.agora())
        ult = con.execute("SELECT preco, data FROM precos WHERE produto_id = ? ORDER BY data DESC LIMIT 1", (p["id"],)).fetchone()
        print(f"#{p['id']:<4} {p['categoria'][:14]:14} {brl(ult['preco']) if ult else '—':>12}  menor 90d "
              f"{brl(e['min']) if e['n'] else '—':>12}  alvo {brl(p['preco_alvo']) if p['preco_alvo'] else '—':>12}  "
              f"{p['loja']:10} {p['titulo'][:50]}")


def cmd_coletar(a) -> None:
    con = db.conectar()
    if a.so in (None, "apis"):
        n, erros = coleta.coletar_apis(con)
        print(f"APIs: {n} ofertas lidas")
        for e in erros:
            print(f"  ! {e}")
    if a.so in (None, "listas"):
        n, abertas, erros = coleta.varrer_listas(con)
        if n or erros:
            print(f"Listas da KaBuM!: {n} produtos lidos, {abertas} com preço em queda viraram oferta")
        for e in erros[:15]:
            print(f"  ! {e}")
    if a.so in (None, "radar"):
        r = coleta.radar(con)
        if r["canais"] or r["erros"]:
            pul = ", ".join(f"{v} {k}" for k, v in sorted(r["pulados"].items(), key=lambda x: -x[1])) or "nenhum"
            print(f"Radar do Telegram: {r['canais']} canais, {r['dicas']} dicas de produto, {r['abertas']} viraram oferta "
                  f"({r['conferidas']} com preço conferido na loja). Pulados: {pul}")
        for e in r["erros"][:15]:
            print(f"  ! {e}")
    if a.so in (None, "vigiados"):
        # o que a varredura acabou de ler não precisa ser relido produto por produto
        lidos, erros = coleta.reler_vigiados(con, idade_min_horas=0 if a.so == "vigiados" else 2)
        total = con.execute("SELECT count(*) FROM produtos WHERE vigiar = 1").fetchone()[0]
        print(f"Vigiados: {lidos} de {total} relidos" + (" (os outros já vieram na varredura)" if lidos + len(erros) < total else ""))
        for e in erros:
            print(f"  ! {e}")


def cmd_curar(a) -> None:
    con = db.conectar()
    r = curadoria.curar(con, todas=a.todas)
    if not r:
        print("Nenhuma oferta nova para avaliar.")
        return
    print(curadoria.tabela(r))
    ap = sum(1 for x in r if x["status"] == "aprovada")
    print(f"\n{ap} aprovadas · {len(r) - ap} descartadas")


def cmd_ofertas(a) -> None:
    con = db.conectar()
    sql = "SELECT o.*, p.titulo, p.categoria, p.loja FROM ofertas o JOIN produtos p ON p.id = o.produto_id"
    args = []
    if a.status:
        sql += " WHERE o.status = ?"
        args.append(a.status)
    for o in con.execute(sql + " ORDER BY o.coletada DESC LIMIT ?", (*args, a.limite)):
        print(f"#{o['id']:<5} {o['status']:11} nota {o['nota'] if o['nota'] is not None else '—':>5}  {brl(o['preco']):>12}  "
              f"{','.join(json.loads(o['canais'] or '[]')) or '—':24} {o['loja']:10} {o['titulo'][:50]}")


def cmd_aprovar(a) -> None:
    con = db.conectar()
    o = con.execute("SELECT * FROM ofertas WHERE id = ?", (a.id,)).fetchone()
    if not o:
        raise SystemExit(f"oferta {a.id} não existe")
    canais = a.canal or json.loads(o["canais"] or "[]")
    if not canais:
        raise SystemExit("diga o canal: --canal <id>")
    for c in canais:
        config.canal(c)
    motivo = json.loads(o["motivo"] or "{}")
    motivo.setdefault("motivos", []).append("aprovada à mão")
    con.execute("UPDATE ofertas SET status = 'aprovada', canais = ?, motivo = ?, nota = coalesce(nota, 0) WHERE id = ?",
                (db.js(canais), db.js(motivo), a.id))
    con.commit()
    print(f"oferta {a.id} aprovada para {', '.join(canais)}. Rode: promo.py fila")


def cmd_descartar(a) -> None:
    con = db.conectar()
    for i in a.ids:
        con.execute("UPDATE ofertas SET status = 'descartada' WHERE id = ?", (i,))
        con.execute("UPDATE posts SET status = 'pulado' WHERE oferta_id = ? AND status = 'fila'", (i,))
    con.commit()
    print(f"{len(a.ids)} descartadas")


def cmd_fila(a) -> None:
    con = db.conectar()
    r = fila.montar(con, a.dia, refazer=a.refazer)
    dia = r["dia"]
    print(f"{r['criados']} posts novos na fila de {dia}")
    for av in r["avisos"]:
        print(f"  ! {av}")
    _resumo_fila(con, dia)
    print(f"\nPainel: {r['painel']}")


def _resumo_fila(con, dia: str) -> None:
    linhas = con.execute("SELECT canal, substr(rodada,12,5) h, status, count(*) n FROM posts WHERE substr(rodada,1,10) = ? "
                         "GROUP BY canal, h, status ORDER BY h, canal", (dia,)).fetchall()
    if not linhas:
        return
    print("\nrodada  canal              fila  postado  fora")
    agrup = {}
    for l in linhas:
        k = (l["h"], l["canal"])
        agrup.setdefault(k, {"fila": 0, "postado": 0, "fora": 0})
        agrup[k]["fila" if l["status"] == "fila" else "postado" if l["status"] == "postado" else "fora"] += l["n"]
    for (h, c), v in sorted(agrup.items()):
        print(f"{h}   {c:18} {v['fila']:>4}  {v['postado']:>7}  {v['fora']:>4}")
    vagas = []
    for c in config.canais():
        cota = sum((c.get("rodadas") or {}).values())
        tem = sum(v["fila"] + v["postado"] for (h, cc), v in agrup.items() if cc == c["id"])
        if tem < cota:
            vagas.append(f"{c['id']} {tem}/{cota}")
    if vagas:
        print(f"\nCanais com vaga sobrando (faltou oferta boa): {', '.join(vagas)}")


def cmd_ganchos(a) -> None:
    con = db.conectar()
    dia = a.dia or db.hoje()
    if a.acao == "exportar":
        saida = []
        for p in con.execute("SELECT p.id, p.canal, p.gancho, p.titulo tc, pr.titulo, pr.categoria, o.preco, o.motivo "
                             "FROM posts p JOIN produtos pr ON pr.id = p.produto_id JOIN ofertas o ON o.id = p.oferta_id "
                             "WHERE p.status = 'fila' AND substr(p.rodada,1,10) = ?", (dia,)):
            saida.append({"post": p["id"], "canal": p["canal"], "categoria": p["categoria"], "titulo_loja": p["titulo"],
                          "preco": p["preco"], "motivos": json.loads(p["motivo"] or "{}").get("motivos", []),
                          "titulo_curto": p["tc"] or "", "gancho": p["gancho"] or ""})
        arq = Path(a.arquivo or fila.pasta_dia(dia) / "ganchos.json")
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{len(saida)} posts em {arq}: preencha titulo_curto e gancho e rode `promo.py ganchos aplicar {arq}`")
    else:
        arq = Path(a.arquivo or fila.pasta_dia(dia) / "ganchos.json")
        itens = json.loads(arq.read_text(encoding="utf-8"))
        for i in itens:
            fila.reescrever(con, int(i["post"]), gancho=(i.get("gancho") or "").strip() or None,
                            titulo=(i.get("titulo_curto") or "").strip() or None)
        fila.gerar_cartoes(con, dia)
        print(f"{len(itens)} posts reescritos. Painel: {fila.painel(con, dia)}")


def cmd_reescrever(a) -> None:
    con = db.conectar()
    fila.reescrever(con, a.post, a.gancho, a.titulo)
    p = con.execute("SELECT rodada, texto FROM posts WHERE id = ?", (a.post,)).fetchone()
    fila.gerar_cartoes(con, p["rodada"][:10])
    fila.painel(con, p["rodada"][:10])
    print(p["texto"])


def cmd_conferir(a) -> None:
    con = db.conectar()
    for l in fila.conferir(con, a.dia or db.hoje(), a.rodada, ids=a.post):
        print(l)


def cmd_painel(a) -> None:
    con = db.conectar()
    dia = a.dia or db.hoje()
    fila.gerar_cartoes(con, dia)
    print(fila.painel(con, dia))


def cmd_postado(a) -> None:
    con = db.conectar()
    n = fila.marcar(con, a.ids, "postado")
    m = fila.marcar(con, a.pulados or [], "pulado")
    print(f"{n} marcados como postados" + (f", {m} pulados" if m else ""))


def cmd_telegram(a) -> None:
    from envio import telegram
    if a.acao == "descobrir-chat":
        print("\n".join(telegram.descobrir_chat()))
        return
    con = db.conectar()
    dia = a.dia or db.hoje()
    sql = "SELECT * FROM posts WHERE substr(rodada,1,10) = ? AND status IN ('fila','postado')"
    args = [dia]
    if a.rodada:
        sql += " AND substr(rodada,12,5) = ?"
        args.append(a.rodada)
    enviados = 0
    for p in con.execute(sql + " ORDER BY rodada, canal", args).fetchall():
        canal = config.canal(p["canal"])
        if a.acao == "espelho":
            chat = (canal.get("telegram") or {}).get("chat_id")
            if not chat or (p["envio"] or "").find("telegram") >= 0:
                continue
            mid = telegram.enviar(chat, p["texto"], p["imagem"])
            con.execute("UPDATE posts SET envio = trim(coalesce(envio,'') || ' telegram') WHERE id = ?", (p["id"],))
        else:
            chat = config.env("TELEGRAM_CHAT_FILA")
            if not chat:
                raise SystemExit("Falta TELEGRAM_CHAT_FILA em promo/.env (rode: promo.py telegram descobrir-chat)")
            if p["status"] != "fila":
                continue
            cabeca = f"#{p['id']} · {canal.get('nome', p['canal'])} · rodada {p['rodada'][11:16]}"
            telegram.enviar(chat, cabeca)
            mid = telegram.enviar(chat, p["texto"], p["imagem"])
        enviados += 1
        con.commit()
        del mid
    print(f"{enviados} posts enviados ao Telegram ({a.acao})")


def cmd_whatsapp(a) -> None:
    from envio import evolution
    cfg = config.ler_json("envio.json", {})
    con = db.conectar()
    if a.acao == "teste":
        canal = config.canal(a.canal) if a.canal else None
        jid = (canal or {}).get("whatsapp_jid") or cfg.get("jid_teste")
        if not jid:
            raise SystemExit("Diga --canal com whatsapp_jid, ou ponha jid_teste em envio.json")
        print("enviado:", evolution.enviar(jid, "Teste do canal-promo ✅"))
        return
    if not evolution.ligado():
        raise SystemExit("Envio automático DESLIGADO (envio.json → modo: semi). Leia a skill promo-automatico antes de ligar.")
    dia = a.dia or db.hoje()
    sql = "SELECT * FROM posts WHERE status = 'fila' AND substr(rodada,1,10) = ?"
    args = [dia]
    if a.rodada:
        sql += " AND substr(rodada,12,5) = ?"
        args.append(a.rodada)
    if a.canal:
        sql += " AND canal = ?"
        args.append(a.canal)
    feitos = 0
    for p in con.execute(sql + " ORDER BY rodada, id", args).fetchall():
        ok, motivo = evolution.pode_enviar_agora(con, cfg)
        if not ok:
            print(f"parado: {motivo}")
            break
        jid = config.canal(p["canal"]).get("whatsapp_jid")
        if not jid:
            print(f"  pulei #{p['id']}: canal {p['canal']} sem whatsapp_jid")
            continue
        mid = evolution.enviar(jid, p["texto"], p["imagem"])
        fila.marcar(con, [p["id"]], "postado", envio="evolution", msg_id=mid)
        feitos += 1
        print(f"  #{p['id']} → {p['canal']}")
        evolution.pausa_humana(cfg)
    print(f"{feitos} posts enviados pelo WhatsApp")


def cmd_vendas(a) -> None:
    con = db.conectar()
    r = metricas.importar(con, Path(a.arquivo), a.loja)
    print(f"{r['novas']} vendas gravadas · {r['sem_canal']} sem canal identificado")
    print("colunas reconhecidas:", ", ".join(f"{k}={v}" for k, v in r["colunas"].items()))


def cmd_seguidores(a) -> None:
    con = db.conectar()
    metricas.seguidores(con, a.canal, a.numero, a.dia)
    print(f"{a.canal}: {a.numero} seguidores anotados")


def cmd_relatorio(a) -> None:
    con = db.conectar()
    texto, info = metricas.relatorio(con, a.dias)
    print(texto)
    print(f"salvo em {info['arquivo']}")


def cmd_status(a) -> None:
    con = db.conectar()
    hoje = db.hoje()
    n = lambda sql, *args: con.execute(sql, args).fetchone()[0]  # noqa: E731
    print(f"canal-promo · {hoje}")
    print(f"  produtos: {n('SELECT count(*) FROM produtos')} ({n('SELECT count(*) FROM produtos WHERE vigiar=1')} vigiados)"
          f" · preços no histórico: {n('SELECT count(*) FROM precos')}")
    print(f"  ofertas: {n('SELECT count(*) FROM ofertas WHERE status=?', 'nova')} novas · "
          f"{n('SELECT count(*) FROM ofertas WHERE status=? AND expira > ?', 'aprovada', db.iso())} aprovadas válidas")
    print(f"  fila de hoje: {n('SELECT count(*) FROM posts WHERE status=? AND substr(rodada,1,10)=?', 'fila', hoje)} para postar · "
          f"{n('SELECT count(*) FROM posts WHERE status=? AND substr(rodada,1,10)=?', 'postado', hoje)} postados")
    _resumo_fila(con, hoje)
    arq = fila.pasta_dia(hoje) / "painel.html"
    if arq.exists():
        print(f"\nPainel: {arq}")


def cmd_dia(a) -> None:
    if not a.sem_coleta:
        cmd_coletar(argparse.Namespace(so=None))
        print()
    cmd_curar(argparse.Namespace(todas=False))
    print()
    cmd_fila(argparse.Namespace(dia=None, refazer=False))


def main() -> None:
    ap = argparse.ArgumentParser(description="canal-promo", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("iniciar"); s.add_argument("--forcar", action="store_true")
    sub.add_parser("verificar")
    sub.add_parser("canais")
    s = sub.add_parser("add")
    s.add_argument("url"); s.add_argument("--preco", type=numero); s.add_argument("--de", type=numero)
    s.add_argument("--pix", type=numero); s.add_argument("--parcelas"); s.add_argument("--cupom")
    s.add_argument("--frete", action="store_true"); s.add_argument("--link"); s.add_argument("--titulo")
    s.add_argument("--imagem"); s.add_argument("--categoria", choices=list(categorias.CATEGORIAS))
    s.add_argument("--vigiar", action="store_true"); s.add_argument("--alvo", type=numero)
    s.add_argument("--normal", type=numero, help="preço normal conferido em site de histórico de preço")
    s.add_argument("--normal-fonte", help="onde o preço normal foi conferido")
    s = sub.add_parser("importar"); s.add_argument("arquivo")
    s = sub.add_parser("vigiar"); s.add_argument("url"); s.add_argument("--alvo", type=numero)
    s.add_argument("--titulo"); s.add_argument("--preco", type=numero)
    s.add_argument("--categoria", choices=list(categorias.CATEGORIAS))
    sub.add_parser("vigiados")
    s = sub.add_parser("coletar"); s.add_argument("--so", choices=["apis", "listas", "radar", "vigiados"])
    s = sub.add_parser("curar"); s.add_argument("--todas", action="store_true")
    s = sub.add_parser("ofertas"); s.add_argument("--status"); s.add_argument("--limite", type=int, default=40)
    s = sub.add_parser("aprovar"); s.add_argument("id", type=int); s.add_argument("--canal", action="append")
    s = sub.add_parser("descartar"); s.add_argument("ids", type=int, nargs="+")
    s = sub.add_parser("fila"); s.add_argument("--dia"); s.add_argument("--refazer", action="store_true")
    s = sub.add_parser("ganchos"); s.add_argument("acao", choices=["exportar", "aplicar"]); s.add_argument("arquivo", nargs="?")
    s.add_argument("--dia")
    s = sub.add_parser("reescrever"); s.add_argument("post", type=int); s.add_argument("--gancho"); s.add_argument("--titulo")
    s = sub.add_parser("conferir"); s.add_argument("--rodada"); s.add_argument("--dia")
    s.add_argument("--post", type=int, nargs="*", help="só estes posts")
    s = sub.add_parser("painel"); s.add_argument("--dia")
    s = sub.add_parser("postado"); s.add_argument("ids", type=int, nargs="*"); s.add_argument("--pulados", type=int, nargs="*")
    s = sub.add_parser("telegram"); s.add_argument("acao", choices=["espelho", "celular", "descobrir-chat"])
    s.add_argument("--rodada"); s.add_argument("--dia")
    s = sub.add_parser("whatsapp"); s.add_argument("acao", choices=["enviar", "teste"]); s.add_argument("--rodada")
    s.add_argument("--canal"); s.add_argument("--dia")
    s = sub.add_parser("vendas"); s.add_argument("acao", choices=["importar"]); s.add_argument("arquivo")
    s.add_argument("--loja", required=True)
    s = sub.add_parser("seguidores"); s.add_argument("canal"); s.add_argument("numero", type=int); s.add_argument("--dia")
    s = sub.add_parser("relatorio"); s.add_argument("--dias", type=int, default=7)
    sub.add_parser("status")
    s = sub.add_parser("dia"); s.add_argument("--sem-coleta", action="store_true")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd.replace("-", "_")](a)


if __name__ == "__main__":
    main()
