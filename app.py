import asyncio
import hmac
import re
from collections import OrderedDict
import os
import secrets
import time
from pathlib import Path
from xml.etree import ElementTree as ET

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, Response
from twilio.request_validator import RequestValidator
from memory import encode, decode, recap
from story import CAST, Story, OPENING, interpret, KEYS, parse

app = FastAPI(docs_url=None, redoc_url=None)
domain = os.getenv("RAILWAY_PUBLIC_DOMAIN")
base = (os.getenv("PUBLIC_URL") or (f"https://{domain}" if domain else "")).rstrip("/")
auth = os.getenv("TWILIO_AUTH_TOKEN", "")
tickets = {}
calls = OrderedDict()
MEMORY_SECONDS = 86400


def caller_key(number):
    if not re.fullmatch(r"\+[1-9][0-9]{6,14}", number):
        return None
    return hmac.digest(auth.encode(), ("station:" + number).encode(), "sha256")


def remember(key, game):
    if key is None:
        return
    calls[key] = (time.monotonic() + MEMORY_SECONDS, encode(game))
    calls.move_to_end(key)
    if len(calls) > 4096:
        calls.popitem(last=False)


def recall(key, now):
    while calls and next(iter(calls.values()))[0] <= now:
        calls.popitem(last=False)
    return decode(calls[key][1]) if key in calls else None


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
        if tickets[old][0] < now:
            del tickets[old]
    token = secrets.token_urlsafe(32)
    key = caller_key(data.get("From", ""))
    previous = recall(key, now)
    tickets[token] = (now + 60, key, previous)
    root = ET.Element("Response")
    relay = ET.SubElement(ET.SubElement(root, "Connect"), "ConversationRelay",
                          url="wss://" + base[8:] + "/relay/" + token, dtmfDetection="true",
                          interruptible="any", language="en-US", ttsProvider="google",
                          voice=CAST[""][3], welcomeGreeting=recap(previous) if previous else OPENING)
    for name, role, language, voice_name, _, _ in CAST.values():
        if language != "en-US":
            ET.SubElement(relay, "Language", code=language, ttsProvider="google", voice=voice_name)
    return Response(ET.tostring(root), media_type="application/xml")


async def handle(ws, phone, key=None, previous=None):
    await ws.accept()
    game = previous or Story()
    task = None
    digits = None

    async def deliver(reply, line=""):
        name, role, language = CAST[line][:3]
        if phone:
            await ws.send_json({"type":"text", "token":reply, "lang":language, "last":True})
        else:
            await ws.send_json(dict(reply=reply, loop=game.loop, clues=game.clues, won=game.won,
                                    plugged=game.plugged, phase=game.phase, speaker=name, role=role,
                                    language=language, ticket=encode(game),
                                    ending=game.ending, mistakes=game.mistakes))

    async def respond(text, keypad):
        nonlocal digits, game
        command = text.lower().strip(" .!?")
        if keypad and text == "#":
            digits = "" if digits is None else None
            return await deliver("Enter ten digits. Hash cancels." if digits is not None else "Cancelled. " + game.guide())
        if digits is not None:
            if not keypad or not re.fullmatch("[0-9]", text):
                return
            digits += text
            if len(digits) < 10:
                return
            command = digits
            digits = None
        if command in ("*", "save", "save game", "ticket", "save my game"):
            code = encode(game)
            return await deliver("Your ticket. " + ", ".join(code) + ". Press hash to enter it on another call.")
        if re.fullmatch("[0-9]{10}", command):
            try:
                game = decode(command)
            except ValueError:
                return await deliver("That ticket didn't scan. Check all ten digits and try again.")
            remember(key, game)
            return await deliver(recap(game))
        if keypad:
            action, aside = KEYS.get(text, "hint"), ""
        elif phone:
            action, aside = await interpret(text, game.phase + ": " + game.guide(), game.plugged)
        else:
            action, aside = parse(text), ""
        reply = game.advance(action, aside)
        if action == "restart" and key is not None:
            calls.pop(key, None)
        else:
            remember(key, game)
        await deliver(reply, game.plugged)

    try:
        if not phone:
            await deliver(OPENING)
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
                    if kind == "dtmf" or not phone:
                        await respond(text, kind == "dtmf")
                    else:
                        task = asyncio.create_task(respond(text, False))
    except (WebSocketDisconnect, TimeoutError):
        pass
    finally:
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@app.websocket("/relay/{token}")
async def relay(ws: WebSocket, token: str):
    expires, key, previous = tickets.pop(token, (0, None, None))
    if expires < time.monotonic():
        return await ws.close(code=1008)
    await handle(ws, True, key, previous)


@app.websocket("/practice")
async def practice(ws: WebSocket):
    if base and ws.headers.get("origin") != base:
        return await ws.close(code=1008)
    await handle(ws, False)
