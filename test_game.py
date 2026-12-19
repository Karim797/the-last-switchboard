import unittest
import itertools
from unittest.mock import patch
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator
from starlette.websockets import WebSocketDisconnect
import app
from story import Story, COLORS, interpret, LINES
import asyncio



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

    def test_local_intents(self):
        for query, expected in [('Get the signalman','tower'), ('help me','hint'),
                                ('May I speak to Ellis','tower'), ('Can I speak to May','carriage'),('the night clerk please','ledger'),
                                ('reverse time','rewind'),('do not choose blue','talk'),
                                ('should I pick red','talk'),('connect the carriage','carriage')]:
            self.assertEqual(asyncio.run(interpret(query, ""))[0],expected,query)

    def test_local_characters(self):
        replies = [asyncio.run(interpret("Are you scared?", "", line))[1] for line in [""]+LINES]
        self.assertEqual(len(set(replies)),4)
        self.assertIn("knocks twice",asyncio.run(interpret("How would you recognize May?", ""))[1])

    def test_conversational_routes(self):
        for phrase, expected in [
            ('May I talk to the operator?', 'rewind'), ('connect me to Ada','rewind'),
            ('connect me to the signal operator','tower'), ('May I talk to Iris?', 'ledger'),
            ('get me the clerk','ledger'), ('could you put me through to May','carriage'),
            ('can we rewind','rewind'), ('what do I do next','hint'),
            ('please connect me to May or Ellis','talk'), ('don’t send me to May','talk'),
            ('I would like to pick the blue track','blue'), ('I think it was the bell','bell'),
            ('can you repeat the last clue','repeat')]:
            self.assertEqual(asyncio.run(interpret(phrase,'listen','ledger'))[0],expected,phrase)
        self.assertEqual(asyncio.run(interpret('connect me to Ada','echo'))[0],'talk')
