"""WhatsApp automático via Evolution API (FASE 2, com o segundo número). DESLIGADO por padrão.

Atenção: a Evolution API conecta um número pelo QR Code, como o WhatsApp Web. NÃO é API oficial da Meta e vai
contra os termos do WhatsApp: o número pode ser banido. Por isso:
  - use só o chip do robô, nunca o número principal;
  - os canais são criados no número principal (dono) e o chip do robô entra como ADMINISTRADOR;
    se o chip cair, os canais e os seguidores continuam com vocês;
  - só liga com envio.json → "modo": "automatico" e com o número já aquecido (ver skill promo-automatico).

Configuração (promo/.env): EVOLUTION_URL (ex.: https://evo.seudominio.com), EVOLUTION_APIKEY, EVOLUTION_INSTANCIA
Cada canal precisa do JID do canal no WhatsApp: canais.json → canal → "whatsapp_jid": "120363...@newsletter".

Rotas (Evolution API v2): POST /message/sendText/{instancia} e POST /message/sendMedia/{instancia}, com o JID
do canal no campo "number". O envio para canais (@newsletter) entrou na v2 em dez/2025: teste com um canal de
teste antes (`promo.py whatsapp teste --canal <id>`).
"""
from __future__ import annotations

import base64
import json
import random
import time
import urllib.error
from pathlib import Path

import config
from fontes import baixar


def _cfg() -> tuple[str, str, str]:
    url, chave, inst = config.env("EVOLUTION_URL"), config.env("EVOLUTION_APIKEY"), config.env("EVOLUTION_INSTANCIA")
    if not (url and chave and inst):
        raise SystemExit("Faltam EVOLUTION_URL, EVOLUTION_APIKEY e EVOLUTION_INSTANCIA em promo/.env")
    return url.rstrip("/"), chave, inst


def ligado() -> bool:
    return config.ler_json("envio.json", {}).get("modo") == "automatico"


def _post(rota: str, corpo: dict) -> dict:
    url, chave, inst = _cfg()
    try:
        bruto = baixar(f"{url}{rota}/{inst}", json.dumps(corpo).encode(),
                       {"Content-Type": "application/json", "apikey": chave})
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Evolution {rota}: HTTP {e.code} {e.read().decode()[:300]}") from e
    return json.loads(bruto.decode() or "{}")


def enviar(jid: str, texto: str, imagem: str | None = None) -> str:
    if imagem and Path(imagem).exists():
        r = _post("/message/sendMedia", {
            "number": jid, "mediatype": "image", "mimetype": "image/png", "caption": texto,
            "media": base64.b64encode(Path(imagem).read_bytes()).decode(), "fileName": Path(imagem).name,
        })
    else:
        r = _post("/message/sendText", {"number": jid, "text": texto})
    return str((r.get("key") or {}).get("id") or r.get("id") or "")


def pausa_humana(cfg: dict) -> None:
    """Espera um tempo aleatório entre posts, para não postar em rajada."""
    ini, fim = cfg.get("intervalo_segundos", [40, 120])
    time.sleep(random.uniform(ini, fim))


def pode_enviar_agora(con, cfg: dict) -> tuple[bool, str]:
    import db
    hora = db.agora().strftime("%H:%M")
    ini, fim = cfg.get("janela", ["08:00", "23:00"])
    if not (ini <= hora <= fim):
        return False, f"fora da janela de envio ({ini}–{fim})"
    hoje = db.agora().date().isoformat()
    n = con.execute("SELECT count(*) FROM posts WHERE envio = 'evolution' AND substr(postado_em,1,10) = ?", (hoje,)).fetchone()[0]
    if n >= cfg.get("max_por_dia", 40):
        return False, f"limite diário atingido ({n})"
    return True, ""
