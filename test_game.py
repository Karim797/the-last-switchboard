import unittest
import itertools
import os
from unittest.mock import patch, AsyncMock
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator
from starlette.websockets import WebSocketDisconnect
import app
from story import Story, COLORS, interpret, LINES
import asyncio
import httpx


class Tests(unittest.TestCase):
    def test_all_puzzles(self):
        for colors, places, sound in itertools.product(itertools.permutations(COLORS),
                itertools.permutations(["pier","mill","orchard"]), range(3)):
            game = Story(routes=colors, landmarks=places, target=sound)
            game.advance(game.solution)
            self.assertFalse(game.won)
            for line in LINES:
                clue = game.advance(line)
                self.assertEqual(game.advance("repeat"), clue)
                game.advance("rewind")
            correct = colors[["pier","mill","orchard"].index(places[sound])]
            game.advance(next(c for c in COLORS if c!=correct))
            self.assertFalse(game.won)
            game.advance(correct)
            self.assertEqual(game.phase,"echo")
            game.advance(LINES[(sound+1)%3])
            self.assertFalse(game.won)
            game.advance(LINES[sound])
            self.assertEqual(game.ending,"The thirteenth chime")
            self.assertTrue(game.won)
            game.advance("restart")
            self.assertFalse(game.clues)

    def test_stay_and_restart(self):
        game = Story()
        for line in LINES:
            game.advance(line)
            game.advance("rewind")
        game.advance(game.solution)
        self.assertIn("first sound", game.advance("repeat"))
        ending = game.advance("rewind")
        self.assertEqual(game.ending, "The night keeper")
        self.assertEqual(game.advance("bell"), ending)
        game.advance("restart")
        self.assertEqual(game.phase, "listen")
        self.assertEqual(game.mistakes, 0)

    def test_browser_isolation(self):
        client = TestClient(app.app)
        with client.websocket_connect("/practice") as a, client.websocket_connect("/practice") as b:
            a.receive_json()
            b.receive_json()
            for sock in (a,b):
                sock.send_json({"type":"dtmf","digit":"2" if sock is a else "1"})
            self.assertEqual(list(a.receive_json()["clues"]), ["tower"])
            self.assertEqual(list(b.receive_json()["clues"]), ["carriage"])

    @patch.dict(os.environ, {"OPENAI_API_KEY":""})
    @patch.object(app,"auth","test-only")
    @patch.object(app,"base","https://example.test")
    def test_phone(self):
        client = TestClient(app.app)
        data = {"CallSid":"CA001","From":"+10000000000"}
        self.assertEqual(client.post("/voice",data=data).status_code,403)
        sig = RequestValidator(app.auth).compute_signature(app.base+"/voice",data)
        response = client.post("/voice",data=data,headers={"X-Twilio-Signature":sig})
        url = ET.fromstring(response.content).find("Connect/ConversationRelay").get("url")
        path = url.removeprefix("wss://example.test")
        with client.websocket_connect(path) as sock:
            sock.send_json({"type":"setup"})
            sock.send_json({"type":"prompt","voicePrompt":"tower","last":False})
            sock.send_json({"type":"interrupt"})
            sock.send_json({"type":"prompt","voicePrompt":"connect the carriage","last":True})
            self.assertIn("glass",sock.receive_json()["token"])
            sock.send_json({"type":"dtmf","digit":"0"})
            self.assertIn("Blackwater",sock.receive_json()["token"])
        with self.assertRaises(WebSocketDisconnect):
            with client.websocket_connect(path):
                pass

    @patch.dict(os.environ, {"OPENAI_API_KEY":"mock"})
    def test_ai_and_timeout(self):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as post:
            post.return_value = httpx.Response(200, request=httpx.Request("POST","https://example.org"),
                json={"choices":[{"message":{"content":'{"action":"tower","aside":""}'}}]})
            self.assertEqual(asyncio.run(interpret("Get the signalman", ""))[0],"tower")
            post.side_effect=httpx.ReadTimeout("test")
            self.assertEqual(asyncio.run(interpret("please connect the ledger",""))[0],"ledger")
