"""Curadoria: nota de 0 a 100 para cada oferta nova, o canal (ou os canais) de destino e o selo do post.

A nota vem principalmente do HISTÓRICO REAL de preço (gravado por nós), não do "de" que a loja mostra:
  até 40  quanto o preço está abaixo da mediana dos últimos 30 dias (20% abaixo = nota cheia)
  +20     menor preço da janela longa (90 dias) · +10 menor dos últimos 30 dias
  -15     preço ACIMA do normal (a "promoção" é mentira)
  até 40  sem histórico, mas com "preço normal conferido" (pesquisado em site de histórico de preço, com a fonte):
          conta como a mediana, sem o bônus de menor preço. É o que faz os canais andarem nas primeiras semanas
  até 25  sem histórico nem preço conferido: desconto anunciado pela loja, com peso menor (40% anunciado = 25)
  +25     bateu o preço-alvo que vocês definiram para um produto vigiado
  +5 cupom · +3 frete grátis · até 7 confiança da loja · até 10 procura da categoria · até 5 comissão
  +3      produto muito vendido (dado da API)
  45 / 20 sem histórico, mas apontada por um canal do radar do Telegram: 45 com o preço conferido na loja, 20 sem
          conferir (regras.json → radar_pontos_conferido / radar_pontos_sem_conferir)

O preço riscado (~de~) só aparece quando existe histórico próprio de pelo menos N dias (regras.json →
riscado_exige_historico_dias): ele é a mediana de 30 dias, nunca o "de" inflado da loja.
"""
from __future__ import annotations

import json

import categorias
import config
import db


def _brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def avaliar(con, oferta, produto, regras: dict, cfg_loja: dict) -> dict:
    preco = oferta["preco"]
    e30 = db.estatisticas(con, produto["id"], regras["janela_curta_dias"])
    e90 = db.estatisticas(con, produto["id"], regras["janela_longa_dias"])
    pts, motivos, alertas = 0.0, [], []
    riscado, selo = None, None
    dias_hist = e90.get("dias_historico", 0)
    tem_hist = e30["n"] >= 3 and dias_hist >= regras["riscado_exige_historico_dias"]
    extra = json.loads(oferta["extra"] or "{}")
    radar = extra.get("radar")

    if tem_hist:
        ref = e30["mediana"]
        queda = (ref - preco) / ref
        pts += max(0.0, min(queda / 0.20, 1.0)) * 40
        if queda >= 0.03:
            motivos.append(f"{queda:.0%} abaixo do preço normal de 30 dias ({_brl(ref)})")
            riscado = round(ref, 2)
        elif queda < -0.02:
            pts -= 15
            alertas.append(f"preço {abs(queda):.0%} ACIMA do normal de 30 dias ({_brl(ref)})")
        if e90["n"] and preco <= e90["min"] + 0.01:
            pts += 20
            janela = regras["janela_longa_dias"] if dias_hist >= regras["janela_longa_dias"] else dias_hist
            selo = f"Menor preço em {janela} dias"
            motivos.append(selo.lower())
        elif preco <= e30["min"] + 0.01:
            pts += 10
            selo = "Menor preço em 30 dias" if dias_hist >= 30 else f"Menor preço em {dias_hist} dias"
            motivos.append(selo.lower())
    elif oferta["preco_normal"]:
        ref = oferta["preco_normal"]
        fonte = oferta["preco_normal_fonte"] or "fonte não informada"
        queda = (ref - preco) / ref
        pts += max(0.0, min(queda / 0.20, 1.0)) * 40
        if queda >= 0.03:
            motivos.append(f"{queda:.0%} abaixo do preço normal conferido ({_brl(ref)}, {fonte})")
            riscado = round(ref, 2)
        elif queda < -0.02:
            pts -= 15
            alertas.append(f"preço acima do normal conferido ({_brl(ref)}, {fonte})")
        alertas.append(f"histórico próprio ainda curto ({dias_hist} dias): usando o preço normal conferido")
    elif radar:
        # dica de outro canal de promoção: alguém já escolheu a oferta; vale mais se o preço foi conferido na loja
        if radar.get("conferido"):
            pts += regras.get("radar_pontos_conferido", 45)
            motivos.append(f"apontada no Telegram por {radar.get('nome_canal') or radar.get('canal')}, preço conferido na loja")
        else:
            pts += regras.get("radar_pontos_sem_conferir", 20)
            motivos.append(f"apontada no Telegram por {radar.get('nome_canal') or radar.get('canal')}")
            alertas.append("preço anunciado pelo outro canal, NÃO conferido: abra a loja e confira antes de postar")
        alertas.append(f"sem histórico nosso ainda ({dias_hist} dias): sem preço riscado")
    else:
        de = oferta["preco_de_loja"]
        if de and de > preco:
            d = (de - preco) / de
            pts += max(0.0, min(d / 0.40, 1.0)) * 25
            motivos.append(f"desconto anunciado pela loja: {d:.0%} (sem histórico nosso ainda)")
        alertas.append(f"sem histórico suficiente ({e90['n']} preços em {dias_hist} dias): sem preço riscado")

    de_loja = oferta["preco_de_loja"]
    if de_loja and e90.get("n") and de_loja > e90["max"] * regras["desconfiar_preco_de_acima"]:
        alertas.append(f"o 'de' da loja ({_brl(de_loja)}) é maior que qualquer preço visto em 90 dias: não usar")

    if produto["preco_alvo"] and preco <= produto["preco_alvo"]:
        pts += 25
        motivos.append(f"bateu o preço-alvo ({_brl(produto['preco_alvo'])})")
        selo = selo or "Preço-alvo atingido"
    if oferta["cupom"]:
        pts += 5
        motivos.append(f"cupom {oferta['cupom']}")
    if oferta["frete_gratis"]:
        pts += 3
    pts += min(cfg_loja.get("confianca", 5), 10) * 0.7
    pts += categorias.demanda(produto["categoria"])
    if oferta["comissao_pct"]:
        pts += min(oferta["comissao_pct"], 10) / 2
    try:
        if int(str(extra.get("vendas") or 0).replace("+", "").replace("k", "000")) >= 1000:
            pts += 3
            motivos.append("muito vendido")
    except ValueError:
        pass
    if not selo and riscado:
        selo = f"-{(riscado - preco) / riscado:.0%}"
    return {"nota": round(max(0.0, min(pts, 100.0)), 1), "motivos": motivos, "alertas": alertas,
            "riscado": riscado, "selo": selo}


def _cabe(canal: dict, produto, preco: float) -> tuple[bool, int]:
    """O canal aceita o produto? Devolve (aceita, especificidade): categoria explícita vale mais que '*'."""
    cats = canal.get("categorias", ["*"])
    grupos = canal.get("grupos", [])
    if produto["categoria"] in cats:
        esp = 2
    elif categorias.grupo(produto["categoria"]) in grupos:
        esp = 1
    elif "*" in cats:
        esp = 0
    else:
        return False, -1
    if produto["categoria"] in canal.get("excluir_categorias", []):
        return False, -1
    lojas = canal.get("lojas", ["*"])
    if "*" not in lojas and produto["loja"] not in lojas:
        return False, -1
    if canal.get("preco_min") and preco < canal["preco_min"]:
        return False, -1
    if canal.get("preco_max") and preco > canal["preco_max"]:
        return False, -1
    return True, esp


def destinos(con, produto, preco: float, nota: float, regras: dict) -> tuple[list[str], list[str]]:
    escolhidos, recusas = [], []
    candidatos = []
    for c in config.canais():
        ok, esp = _cabe(c, produto, preco)
        if not ok:
            continue
        minimo = c.get("nota_minima", regras["nota_minima_padrao"])
        if nota < minimo:
            recusas.append(f"{c['id']}: nota {nota} < {minimo}")
            continue
        candidatos.append((c.get("tipo") == "principal", -esp, c["id"]))
    nicho = sorted(x for x in candidatos if not x[0])
    principais = [x for x in candidatos if x[0]]
    ordem = ([nicho[0]] if nicho else []) + principais + nicho[1:]
    for _, _, cid in ordem:
        ult = db.ultimo_post(con, produto["id"], cid)
        if ult:
            dias = (db.agora() - db.datetime.fromisoformat(ult["rodada"])).total_seconds() / 86400
            caiu = ult["preco"] and preco <= ult["preco"] * (1 - regras["queda_extra_para_repetir"])
            if dias < regras["dias_sem_repetir_no_canal"] and not caiu:
                recusas.append(f"{cid}: já postado há {dias:.1f} dias sem queda nova de preço")
                continue
        escolhidos.append(cid)
        if len(escolhidos) >= regras["max_canais_por_oferta"]:
            break
    return escolhidos, recusas


def curar(con, todas: bool = False) -> list[dict]:
    regras = config.regras()
    lojas = config.lojas()
    filtro = "status IN ('nova','aprovada')" if todas else "status = 'nova'"
    resultado = []
    con.execute("UPDATE ofertas SET status = 'expirada' WHERE status IN ('nova','aprovada') AND expira < ?", (db.iso(),))
    for o in con.execute(f"SELECT * FROM ofertas WHERE {filtro} ORDER BY coletada").fetchall():
        p = con.execute("SELECT * FROM produtos WHERE id = ?", (o["produto_id"],)).fetchone()
        av = avaliar(con, o, p, regras, lojas.get(p["loja"], {}))
        canais_ok, recusas = destinos(con, p, o["preco"], av["nota"], regras)
        av["recusas"] = recusas
        status = "aprovada" if canais_ok else "descartada"
        con.execute("UPDATE ofertas SET nota = ?, motivo = ?, canais = ?, status = ? WHERE id = ?",
                    (av["nota"], db.js(av), db.js(canais_ok), status, o["id"]))
        resultado.append({"oferta": o["id"], "produto": p["titulo"], "categoria": p["categoria"], "preco": o["preco"],
                          "status": status, "canais": canais_ok, **av})
    con.commit()
    return sorted(resultado, key=lambda r: -r["nota"])


def tabela(resultado: list[dict]) -> str:
    linhas = [f"{'id':>5} {'nota':>5}  {'preço':>12}  {'categoria':15} {'canais':28} produto"]
    for r in resultado:
        linhas.append(f"{r['oferta']:>5} {r['nota']:>5}  {_brl(r['preco']):>12}  {r['categoria'][:15]:15} "
                      f"{','.join(r['canais']) or '—':28} {r['produto'][:55]}")
        for m in r["motivos"][:3]:
            linhas.append(f"{'':>13}+ {m}")
        for a in r["alertas"][:2]:
            linhas.append(f"{'':>13}! {a}")
    return "\n".join(linhas)
