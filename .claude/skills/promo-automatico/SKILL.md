---
name: promo-automatico
description: >-
  Fase 2 dos canais de promoção (pacote canal-promo): liga o envio AUTOMÁTICO no WhatsApp com o segundo número
  (chip do robô) pela Evolution API, como administrador dos canais, com aquecimento do chip, janela de horário,
  intervalo aleatório, limite diário e plano B se o número cair. Explica os riscos (não é API oficial; o número
  pode ser banido) antes de qualquer passo. Use quando pedirem "automatizar de vez", "postar sozinho no
  WhatsApp", "chegou o segundo celular", "Evolution API", "conectar o número do robô", "modo automático".
---

# Envio automático (segundo número)

**Leia para a pessoa antes de começar:** a Evolution API conecta o número pelo QR Code, como o WhatsApp Web, e
manda as mensagens sozinha. Não é API oficial da Meta e vai contra os termos do WhatsApp: **o número pode ser
banido a qualquer momento**. Por isso o desenho é este:
- o **número principal** é o dono dos canais e nunca é conectado à automação;
- o **chip do robô** entra como **administrador** de cada canal;
- se o chip cair, os canais e os seguidores continuam: tira o admin banido, põe outro chip.

Sem a pessoa concordar com esse risco, fique no modo semi (que já funciona) e no espelho do Telegram (oficial).

## 1. Preparar o chip (1 a 2 semanas antes)

Número novo que já começa mandando dezenas de mensagens é o perfil que mais toma ban. Antes de ligar:
1. Chip novo no segundo celular, WhatsApp normal (não o Business), foto e nome.
2. Uso humano por 7 a 14 dias: conversar com alguns contatos, entrar em 1 ou 2 grupos, responder mensagens.
3. Do número principal, convide o chip como **administrador** de cada canal e aceite no chip.
4. Faça alguns posts à mão pelo chip, em horários diferentes, ao longo de alguns dias.

## 2. Subir a Evolution API

Passo a passo em `references/evolution.md` (Docker numa VPS pequena, sempre ligada). Ao fim:
- `EVOLUTION_URL`, `EVOLUTION_APIKEY` e `EVOLUTION_INSTANCIA` em `promo/.env`;
- instância conectada pelo QR Code **com o chip do robô**;
- o JID de cada canal (`120363…@newsletter`) em `canais.json → whatsapp_jid`.

## 3. Testar

```bash
python3 promo/lib/promo.py whatsapp teste --canal hardware     # manda "Teste do canal-promo ✅"
```
Apague o teste no canal. Teste também um post com imagem (rode `whatsapp enviar --canal hardware --rodada <h>`
com só um post na fila). O envio para Canais entrou na Evolution API v2 em dez/2025: se a mensagem não aparecer,
atualize a Evolution e confira o JID.

## 4. Ligar

`promo/config/envio.json`:
```json
{"modo": "automatico", "janela": ["08:00", "23:00"], "intervalo_segundos": [40, 120], "max_por_dia": 40}
```
- `janela`: fora dela não envia.
- `intervalo_segundos`: espera aleatória entre posts (nada de rajada).
- `max_por_dia`: teto de posts do robô por dia, somando os canais. Comece com 15 a 20 e suba aos poucos.

Envio:
```bash
python3 promo/lib/promo.py conferir --rodada 18:00
python3 promo/lib/promo.py whatsapp enviar --rodada 18:00
```
Cada post enviado vira "postado" (envio = evolution). Agendamento: um cron/tarefa agendada por rodada no
servidor que roda o `promo.py` (conferir + enviar), ou a tarefa agendada do Claude, se a pessoa preferir.

## 5. Manter seguro

- Mesmo ligado, olhe o painel uma vez por dia (oferta estranha passa pela curadoria às vezes).
- Varie: não poste sempre no minuto exato (o intervalo aleatório já ajuda; varie também a hora da rodada em
  alguns minutos).
- Não use o chip do robô para mais nada automático (grupos, DMs em massa).
- **Sinais de risco** (desconexão frequente, aviso do WhatsApp, mensagens não entregues): volte para
  `"modo": "semi"` na hora e espere uns dias.
- **Plano B**: se o chip for banido, no número principal remova-o dos administradores, prepare outro chip
  (passo 1) e continue no semi enquanto isso. Os seguidores não percebem.
