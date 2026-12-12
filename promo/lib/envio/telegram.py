"""Telegram (API oficial de bots, permitido e sem risco de banimento).

Dois usos:
  espelho   posta sozinho nos canais do Telegram de vocês (canais.json → canal → "telegram": {"chat_id": "@seucanal"})
            O bot precisa ser ADMINISTRADOR do canal do Telegram com permissão de publicar.
  celular   manda a fila da rodada para o chat de vocês com o bot (TELEGRAM_CHAT_FILA), um post por mensagem:
            no celular é só segurar a mensagem, copiar e colar no canal do WhatsApp.

Chaves em promo/.env: TELEGRAM_BOT_TOKEN (do @BotFather) e, para o modo celular, TELEGRAM_CHAT_FILA
(o id do chat de vocês com o bot; `promo.py telegram descobrir-chat` mostra depois de mandar /start para o bot).

Limites do Telegram: legenda de foto até 1024 caracteres (acima disso vai foto e texto separados).
"""
from __future__ import annotations

import json
import time
import urllib.error
from pathlib import Path

import config
from envio import multipart
from fontes import baixar
from posts import para_telegram

API = "https://api.telegram.org"


def _token() -> str:
    t = config.env("TELEGRAM_BOT_TOKEN")
    if not t:
        raise SystemExit("Falta TELEGRAM_BOT_TOKEN em promo/.env (crie o bot no @BotFather)")
    return t


def chamar(metodo: str, campos: dict, arquivos: dict | None = None) -> dict:
    base = config.env("TELEGRAM_API", API)
    url = f"{base}/bot{_token()}/{metodo}"
    if arquivos:
        corpo, tipo = multipart(campos, arquivos)
    else:
        corpo, tipo = json.dumps(campos).encode(), "application/json"
    for tentativa in range(3):
        try:
            resp = json.loads(baixar(url, corpo, {"Content-Type": tipo}).decode())
        except urllib.error.HTTPError as e:
            resp = json.loads(e.read().decode() or "{}")
        if resp.get("ok"):
            return resp["result"]
        espera = resp.get("parameters", {}).get("retry_after")
        if espera and tentativa < 2:
            time.sleep(espera + 1)
            continue
        raise RuntimeError(f"Telegram {metodo}: {resp.get('description')}")
    raise RuntimeError(f"Telegram {metodo}: muitas tentativas")


def enviar(chat_id: str, texto: str, imagem: str | None = None) -> str:
    """Manda um post (foto + legenda, ou só texto). Devolve o id da mensagem."""
    html = para_telegram(texto)
    if imagem and Path(imagem).exists() and len(html) <= 1024:
        r = chamar("sendPhoto", {"chat_id": chat_id, "caption": html, "parse_mode": "HTML"},
                   {"photo": (Path(imagem).name, Path(imagem).read_bytes())})
        return str(r["message_id"])
    if imagem and Path(imagem).exists():
        chamar("sendPhoto", {"chat_id": chat_id}, {"photo": (Path(imagem).name, Path(imagem).read_bytes())})
    r = chamar("sendMessage", {"chat_id": chat_id, "text": html, "parse_mode": "HTML",
                               "link_preview_options": {"is_disabled": bool(imagem)}})
    return str(r["message_id"])


def descobrir_chat() -> list[str]:
    linhas = []
    for u in chamar("getUpdates", {}):
        msg = u.get("message") or u.get("channel_post") or {}
        chat = msg.get("chat", {})
        if chat:
            linhas.append(f"{chat.get('id')}  {chat.get('type')}  {chat.get('title') or chat.get('username') or chat.get('first_name')}")
    return sorted(set(linhas)) or ["Nenhuma mensagem: mande /start para o bot e rode de novo"]
