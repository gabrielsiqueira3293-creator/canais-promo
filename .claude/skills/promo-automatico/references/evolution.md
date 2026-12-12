# Evolution API: subir, conectar e achar o JID dos canais

Projeto: github.com/EvolutionAPI/evolution-api (documentação em doc.evolution-api.com). Versões e variáveis
mudam: confira o README da versão que for instalar. Este é o caminho básico.

## 1. Servidor

- Uma VPS pequena (1 vCPU, 1–2 GB de RAM) com Docker, ligada o tempo todo, ou um computador que fique ligado.
- Domínio ou IP com HTTPS (proxy reverso como Caddy ou Nginx) se for acessar de fora.

## 2. Subir com Docker Compose (molde)

```yaml
services:
  evolution:
    image: evoapicloud/evolution-api:latest   # confira o nome da imagem no README atual
    restart: always
    ports: ["8080:8080"]
    environment:
      AUTHENTICATION_API_KEY: "<troque por uma chave longa>"
      # banco e cache: siga o .env de exemplo do repositório (Postgres/Redis), conforme a versão
    volumes:
      - evolution_instances:/evolution/instances
volumes:
  evolution_instances:
```
`docker compose up -d` e abra `http://<servidor>:8080` (o manager web fica em `/manager` nas versões v2).

## 3. Criar a instância e conectar o chip

1. No manager (ou pela API), crie a instância (ex.: `robo`).
2. Gere o QR Code e leia **com o WhatsApp do chip do robô** (Aparelhos conectados → Conectar aparelho).
3. Ponha no `promo/.env`:
```
EVOLUTION_URL=https://<seu servidor>
EVOLUTION_APIKEY=<a AUTHENTICATION_API_KEY>
EVOLUTION_INSTANCIA=robo
```

## 4. Achar o JID de cada canal

O JID de um Canal termina em `@newsletter` (ex.: `120363012345678901@newsletter`). Caminhos:
- pela própria Evolution: versões recentes têm a consulta de canais da instância (`findChannels`, entrou junto
  com o envio para canais); veja na documentação/manager da sua versão;
- pelo webhook/eventos da instância: quando o chip (admin) posta no canal, o evento traz o `remoteJid` do canal.

Ponha cada JID em `canais.json → whatsapp_jid` e rode `promo.py whatsapp teste --canal <id>`.

## 5. Rotas usadas pelo pacote

| rota | corpo |
|---|---|
| `POST /message/sendText/{instancia}` | `{"number": "<jid>", "text": "<texto>"}` |
| `POST /message/sendMedia/{instancia}` | `{"number": "<jid>", "mediatype": "image", "mimetype": "image/png", "caption": "<texto>", "media": "<base64>", "fileName": "oferta.png"}` |

Cabeçalho `apikey: <EVOLUTION_APIKEY>`. Se a sua versão usar outro formato de corpo, ajuste
`promo/lib/envio/evolution.py` (é o único lugar).
