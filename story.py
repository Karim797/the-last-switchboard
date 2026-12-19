"""A phone mystery. Only the switchboard can change the outcome."""
from dataclasses import dataclass, field
import random
import re
import os
import httpx

LINES = ["carriage", "tower", "ledger"]
COLORS = ["red", "blue", "green"]
OPENING = ("Blackwater station, eleven fifty-nine. I'm Ada. My sister's train vanishes at midnight. "
           "One line before the clock resets. Say carriage, tower, or ledger. Or press one, two, or three.")
ACTIONS = LINES + COLORS + ["rewind", "repeat", "hint", "talk", "restart"]
KEYS = dict(zip("1234560789", LINES + COLORS + ["rewind", "repeat", "hint", "restart"]))


def parse(text):
    words = re.sub(r"[^a-z0-9 ]", " ", text.lower()).strip()
    if words in KEYS:
        return KEYS[words]
    for pattern, action in [
        ("start over|new game|restart", "restart"),
        ("again|repeat|pardon", "repeat"),
        ("rewind|reset|midnight|turn back|go back|next loop|zero", "rewind"),
        ("help|hint|options|eight", "hint"),
        ("carriage|coach|passenger|sister|train|car|one", "carriage"),
        ("tower|signal box|two", "tower"),
        ("ledger|book|log|records|three", "ledger"),
        ("red|read track|four", "red"), ("blue|blew|five", "blue"), ("green|six", "green")]:
        if re.search(r'\b(' + pattern + r')\b', words):
            return action
    return "talk"


async def interpret(text, scene):
    fallback = parse(text)
    key = os.getenv("OPENAI_API_KEY")
    if not key or text in KEYS:
        return fallback, ""
    prompt = (
        "You are Ada at Blackwater station in 1936. Your sister May is on the missing train. "
        "Classify the caller's request. Return JSON with action from " + ", ".join(ACTIONS) +
        " and aside. Carriage means listen to passengers, tower means inspect signals, ledger means "
        "read route records. Choose a color ONLY for an explicit routing command or a bare color. "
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

    def guide(self):
        if self.won:
            return "Press nine for a new mystery."
        if self.plugged:
            return "Press zero to rewind, or seven to hear that clue again."
        missing = [f"{name}, {i}" for i, name in enumerate(LINES, 1) if name not in self.clues]
        if missing:
            return "Try " + " or ".join(missing) + "."
        return "Match the sound to the route. Red is four, blue five, green six."

    def evidence(self):
        sound = ["a whistle", "a bell", "a drum"]
        locations = ["pier", "mill", "orchard"]
        # A second permutation prevents a fixed sound-to-landmark shortcut.
        order = self.landmarks
        return {
            "carriage": f"May's tapping on the glass. Behind her I hear {sound[self.target]}. Remember the sound.",
            "tower": "The signal key reads: " + ". ".join(
                f"{s} at the {order[i]}" for i, s in enumerate(sound)) + ".",
            "ledger": "The night routes: " + ". ".join(
                f"{place} takes {self.routes[locations.index(place)]}" for place in locations) + "."
        }

    landmarks: list = field(default_factory=lambda: random.sample(["pier","mill","orchard"],3))

    @property
    def solution(self):
        return self.routes[["pier","mill","orchard"].index(self.landmarks[self.target])]

    def advance(self, action, aside=""):
        if action == "restart":
            self.__init__()
        elif action == "repeat":
            return self.last
        elif self.won:
            self.last = "May is home. The clock is moving. " + self.guide()
        elif action == "rewind":
            self.loop += 1
            self.plugged = ""
            self.last = "Blackwater. Eleven fifty-nine. Why is your voice familiar? " + self.guide()
        elif action == "hint":
            self.last = "Listen for a sound, find its landmark, then the track. " + self.guide()
        elif action in LINES and not self.plugged:
            self.plugged = action
            self.clues[action] = self.evidence()[action]
            self.last = self.clues[action] + " " + self.guide()
        elif action in COLORS and len(self.clues) == 3 and not self.plugged:
            if action == self.solution:
                self.won = True
                self.last = (f"The {action} points are locked. Listen. Twelve oh one. "
                             "I've never seen twelve oh one. May is waving through the window. "
                             "She says you called every night for thirty years. Tonight you got through.")
            else:
                self.loop += 1
                self.last = "Empty rails. The clock slipped back. " + self.guide()
        elif self.plugged:
            self.last = (aside or "The line's still buzzing.") + " " + self.clues[self.plugged] + " " + self.guide()
        else:
            self.last = (aside or "I stitched May's name into her coat. I promised I'd find her.") + " " + self.guide()
        return self.last
