"""A phone mystery. Only the switchboard can change the outcome."""
from dataclasses import dataclass, field
import random
import re
import os
import httpx

LINES = ["carriage", "tower", "ledger"]
COLORS = ["red", "blue", "green"]
SOUNDS = ["whistle", "bell", "drum"]
PLACES = ["pier", "mill", "orchard"]
# Operator, passenger, signalman and clerk each have a separate voice and knowledge boundary.
CAST = {
    "": ("Ada", "Operator", "en-US", "en-US-Standard-C",
         "You run the switchboard. May is your sister. Protective, haunted, quietly hopeful.",
         "I'm Ada. Every midnight I lose my sister. Every minute you give me another chance."),
    "carriage": ("May", "Passenger", "en-GB", "en-GB-Standard-A",
                 "You are Ada's younger sister on the train. Speak in short, breathless images. You know only the sound.",
                 "It's May. Ada stitched my name into my coat. She always said I'd get lost."),
    "tower": ("Ellis", "Signalman", "en-AU", "en-AU-Standard-B",
              "You are a precise signalman who knows only the landmark key. Speak like a clipped radio operator.",
              "Ellis here. Thirty winters in this tower. I can read the fog by ear."),
    "ledger": ("Iris", "Night clerk", "en-IN", "en-IN-Standard-D",
               "You are a meticulous clerk with a dry wit. You know only the ledger routes.",
               "Iris, night clerk. Two sisters booked tickets. Only one name appears in my ledger.")
}
FINAL = ("May is safe, but my clock is stuck. Speak the first sound to bring me through. "
         "Whistle, one. Bell, two. Drum, three. Or press zero to let me stay.")
OPENING = ("Blackwater station, eleven fifty-nine. I'm Ada. My sister's train vanishes at midnight. "
           "May in the carriage, one. Ellis in the tower, two. Iris at the ledger, three. Star saves. Hash restores.")
ACTIONS = LINES + COLORS + SOUNDS + ["stay"] + ["rewind", "repeat", "hint", "talk", "restart"]
KEYS = dict(zip("1234560789", LINES + COLORS + ["rewind", "repeat", "hint", "restart"]))


def parse(text):
    words = re.sub(r"[^a-z0-9 ]", " ", text.lower()).strip()
    if words in KEYS:
        return KEYS[words]
    if re.search(r"\b(who are you|your name|tell me about yourself|how are you|what do you remember)\b", words):
        return "talk"
    for pattern, action in [
        ("may|mae", "carriage"), ("ellis|alice", "tower"), ("iris", "ledger"),
        ("start over|new game|restart", "restart"),
        ("repeat|pardon|say that again|again", "repeat"),
        ("let .*stay|leave ada|stay|leave her", "stay"),
        ("whistle|whistling", "whistle"), ("bell|bells", "bell"), ("drum|drums", "drum"),
        ("rewind|reset|midnight|turn back|go back|next loop|zero", "rewind"),
        ("help|hint|options|eight", "hint"),
        ("red|read track|four", "red"), ("blue|blew|five", "blue"), ("green|six", "green"),
        ("carriage|coach|passenger|sister|train|car|one", "carriage"),
        ("tower|signal box|two", "tower"),
        ("ledger|book|log|records|three", "ledger"),
    ]:
        if re.search(r'\b(' + pattern + r')\b', words):
            return action
    return "talk"


async def interpret(text, scene, line=""):
    fallback = parse(text)
    key = os.getenv("OPENAI_API_KEY")
    if text.lower().strip(" .!?") in ACTIONS or not key or text in KEYS:
        return fallback, ""
    prompt = (
        f"You are {CAST[line][0]} at Blackwater station in 1936. {CAST[line][4]} "
        "Map requests for May to carriage, Ellis to tower and Iris to ledger. "
        "Never impersonate another speaker. "
        "Classify the caller's request. Return JSON with action from " + ", ".join(ACTIONS) +
        " and aside. Carriage means listen to passengers, tower means inspect signals, ledger means "
        "read route records. Choose a color ONLY for an explicit routing command or a bare color. "
        "During the final echo classify a named sound as whistle, bell or drum. Stay means leave Ada behind. "
        "For questions, feelings, negations or uncertainty choose talk and write a warm, specific, "
        "in-character English aside of at most 15 words. No facts about clues, results or actions. "
        "Never claim to have connected a line. For other intents leave aside empty. State: " + scene)
    try:
        async with httpx.AsyncClient(timeout=2.8, trust_env=False) as client:
            response = await client.post("https://api.openai.com/v1/chat/completions",
                headers={"Authorization": "Bearer " + key},
                json={"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                      "response_format": {"type": "json_object"},
                      "messages": [{"role":"system","content":prompt},
                                   {"role":"user","content":text[:450]}]})
            response.raise_for_status()
            import json
            result = json.loads(response.json()["choices"][0]["message"]["content"])
            action = result["action"]
            if action in ACTIONS and isinstance(result.get("aside"), str):
                return action, result["aside"][:160] if action == "talk" else ""
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        pass
    return fallback, ""


@dataclass
class Story:
    routes: list = field(default_factory=lambda: random.sample(COLORS, 3))
    target: int = field(default_factory=lambda: random.randrange(3))
    loop: int = 1
    plugged: str = ""
    clues: dict = field(default_factory=dict)
    won: bool = False
    last: str = OPENING

    routed: bool = False
    ending: str = ""
    mistakes: int = 0
    landmarks: list = field(default_factory=lambda: random.sample(PLACES, 3))

    @property
    def phase(self):
        if self.won:
            return "ending"
        if self.routed:
            return "echo"
        if len(self.clues) == 3 and not self.plugged:
            return "route"
        return "listen"

    def guide(self):
        if self.won:
            return "Press nine for a new mystery."
        if self.routed:
            return FINAL
        if self.plugged:
            return "Zero to rewind. Seven repeats the clue."
        missing = [f"{name}, {i}" for i, name in enumerate(LINES, 1) if name not in self.clues]
        if missing:
            return "Try " + " or ".join(missing) + "."
        return "Match the sound to the route. Red is four, blue five, green six."

    def evidence(self):
        sound = ["a " + name for name in SOUNDS]
        locations = PLACES
        # A second permutation prevents a fixed sound-to-landmark shortcut.
        order = self.landmarks
        return {
            "carriage": f"Ada? It's May. I'm tapping on the glass. I hear {sound[self.target]}. Remember the sound.",
            "tower": "Ellis, signal tower. Copy this key: " + ". ".join(
                f"{s} at the {order[i]}" for i, s in enumerate(sound)) + ".",
            "ledger": "Iris speaking. Night routes: " + ". ".join(
                f"{place} takes {self.routes[locations.index(place)]}" for place in locations) + "."
        }



    @property
    def solution(self):
        return self.routes[PLACES.index(self.landmarks[self.target])]

    def resolve_echo(self, action):
        if action in LINES:
            action = SOUNDS[LINES.index(action)]
        if action in ("rewind", "stay"):
            self.won = True
            self.ending = "The night keeper"
            return ("The train pulls away. May is home. I stay at the board. "
                    "Somewhere another telephone rings. Blackwater station, eleven fifty-nine. "
                    "Press nine to try a different ending.")
        if action == SOUNDS[self.target]:
            self.won = True
            self.ending = "The thirteenth chime"
            return (f"The {action}. That's what I heard the night I disappeared. "
                    "Twelve oh one. I can see May. She's holding two tickets. "
                    "One of them has my name on it. Thank you for remembering me. Press nine to play again.")
        if action in SOUNDS:
            self.mistakes += 1
            return "That sound is fading. Listen again. " + self.clues["carriage"] + " " + FINAL
        if action == "hint":
            return self.clues["carriage"] + " " + FINAL
        return FINAL

    def advance(self, action, aside=""):
        if action == "restart":
            self.__init__()
        elif action == "repeat":
            if self.plugged:
                self.last = self.clues[self.plugged] + " " + self.guide()
            return self.last
        elif self.won:
            return self.last
        elif action == "talk":
            self.last = (aside or CAST[self.plugged][5]) + " " + self.guide()
        elif self.routed:
            self.last = self.resolve_echo(action)
        elif action == "rewind":
            self.loop += 1
            self.plugged = ""
            echoes = ["Blackwater. Eleven fifty-nine. Have we spoken?",
                      "Blackwater. I knew you would call. How did I know that?",
                      "Your handwriting is on my desk. Three lines. One train."]
            if self.clues:
                self.last = echoes[len(self.clues) - 1] + " " + self.guide()
            else:
                self.last = OPENING
        elif action == "hint":
            self.last = "Listen for a sound, find its landmark, then the track. " + self.guide()
        elif action in LINES and not self.plugged:
            self.plugged = action
            self.clues[action] = self.evidence()[action]
            self.last = self.clues[action] + " " + self.guide()
        elif action in COLORS and len(self.clues) == 3 and not self.plugged:
            if action == self.solution:
                self.routed = True
                self.last = f"The {action} points lock. Wait. There's a second ticket. " + FINAL
            else:
                self.mistakes += 1
                self.loop += 1
                self.last = "Empty rails. The clock slipped back. " + self.guide()
        elif self.plugged:
            self.last = "Only one patch per minute. " + self.guide()
        else:
            self.last = self.guide()
        return self.last
