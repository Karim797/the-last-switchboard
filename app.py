import asyncio
import os
import secrets
import time
from pathlib import Path
from xml.etree import ElementTree as ET

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, Response
from twilio.request_validator import RequestValidator
from story import Story, OPENING, interpret, KEYS, parse

app = FastAPI(docs_url=None, redoc_url=None)
domain = os.getenv("RAILWAY_PUBLIC_DOMAIN")
base = (os.getenv("PUBLIC_URL") or (f"https://{domain}" if domain else "")).rstrip("/")
auth = os.getenv("TWILIO_AUTH_TOKEN", "")
tickets = {}


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/voice")
async def voice(request: Request):
    if not auth or not base.startswith("https://"):
        raise HTTPException(503, "Configure phone credentials")
    data = await request.form()
    if not RequestValidator(auth).validate(base + "/voice", data, request.headers.get("x-twilio-signature","")):
        raise HTTPException(403)
    now = time.monotonic()
    for old in list(tickets):
        if tickets[old] < now:
            del tickets[old]
    token = secrets.token_urlsafe(32)
    tickets[token] = now + 60
    root = ET.Element("Response")
    ET.SubElement(ET.SubElement(root, "Connect"), "ConversationRelay",
                  url="wss://" + base[8:] + "/relay/" + token, dtmfDetection="true",
                  interruptible="any", language="en-US", welcomeGreeting=OPENING)
    return Response(ET.tostring(root), media_type="application/xml")


async def handle(ws, phone):
    await ws.accept()
    game = Story()
    task = None

    async def respond(text, keypad):
        if keypad:
            action, aside = KEYS.get(text, "hint"), ""
        elif phone:
            action, aside = await interpret(text, game.phase + ": " + game.guide())
        else:
            action, aside = parse(text), ""
        reply = game.advance(action, aside)
        if phone:
            await ws.send_json({"type":"text", "token":reply, "last":True})
        else:
            await ws.send_json(dict(reply=reply, loop=game.loop, clues=game.clues, won=game.won,
                                    plugged=game.plugged, phase=game.phase,
                                    ending=game.ending, mistakes=game.mistakes))

    try:
        if not phone:
            await respond("9", True)
        async with asyncio.timeout(600):
            while True:
                msg = await ws.receive_json()
                kind = msg.get("type")
                if kind == "prompt" and msg.get("last") is not True:
                    continue
                if kind not in ("prompt","dtmf","interrupt"):
                    continue
                if task:
                    task.cancel()
                    await asyncio.gather(task,return_exceptions=True)
                if kind != "interrupt":
                    text = str(msg.get("digit" if kind=="dtmf" else "voicePrompt",""))[:450].strip()
                    task = asyncio.create_task(respond(text, kind=="dtmf"))
    except (WebSocketDisconnect, TimeoutError):
        pass
    finally:
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@app.websocket("/relay/{token}")
async def relay(ws: WebSocket, token: str):
    if tickets.pop(token, 0) < time.monotonic():
        return await ws.close(code=1008)
    await handle(ws, True)


@app.websocket("/practice")
async def practice(ws: WebSocket):
    if base and ws.headers.get("origin") != base:
        return await ws.close(code=1008)
    await handle(ws, False)
