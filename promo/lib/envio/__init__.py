"""Envio dos posts. Hoje (semiautomático): painel + Telegram. Depois (segundo número): WhatsApp via Evolution API."""
from __future__ import annotations

import json
import mimetypes
import uuid


def multipart(campos: dict, arquivos: dict) -> tuple[bytes, str]:
    """Corpo multipart/form-data só com a biblioteca padrão. arquivos: nome → (nome_arquivo, bytes)."""
    limite = uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        if v is None:
            continue
        valor = v if isinstance(v, str) else json.dumps(v)
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{valor}\r\n'.encode())
    for k, (nome, dados) in arquivos.items():
        tipo = mimetypes.guess_type(nome)[0] or "application/octet-stream"
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"; filename="{nome}"\r\n'
                      f"Content-Type: {tipo}\r\n\r\n".encode() + dados + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"
