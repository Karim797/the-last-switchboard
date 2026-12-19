"""Small portable game saves, independent of a provider or persistent disk."""
from itertools import permutations
import re
from story import Story, PLACES, COLORS, LINES, CAST, SOUNDS

ROUTES = list(permutations(COLORS))
LANDMARKS = list(permutations(PLACES))
PATCHES = [""] + LINES
ENDINGS = ["", "The night keeper", "The thirteenth chime"]


def encode(game):
    # 108 puzzle layouts, 32 patch/clue states and 4 story outcomes.
    layout = (ROUTES.index(tuple(game.routes)) * 6 + LANDMARKS.index(tuple(game.landmarks))) * 3 + game.target
    mask = sum(1 << i for i, name in enumerate(LINES) if name in game.clues)
    outcome = ENDINGS.index(game.ending) + int(game.routed)
    state = ((layout * 8 + mask) * 4 + PATCHES.index(game.plugged)) * 4 + outcome
    body = f"{state:05d}{min(game.loop,99):02d}{min(game.mistakes,99):02d}"
    # Detect single-digit transcription errors. This is game data, not an account credential.
    return body + str(sum(map(int, body)) % 10)


def decode(code):
    if not re.fullmatch(r"[0-9]{10}", code) or sum(map(int, code[:-1])) % 10 != int(code[-1]):
        raise ValueError("Invalid ticket")
    state, outcome = divmod(int(code[:5]), 4)
    state, patch = divmod(state, 4)
    layout, mask = divmod(state, 8)
    pair, target = divmod(layout, 3)
    routes, places = divmod(pair, 6)
    loop = int(code[5:7])
    if routes >= 6 or not loop or (patch and not mask & (1 << (patch-1))) or (outcome and (patch or mask != 7)):
        raise ValueError("Invalid game state")
    game = Story(routes=list(ROUTES[routes]), landmarks=list(LANDMARKS[places]), target=target,
                 loop=loop, mistakes=int(code[7:9]), plugged=PATCHES[patch], routed=bool(outcome))
    game.clues = {line: clue for i, (line, clue) in enumerate(game.evidence().items()) if mask & (1 << i)}
    if outcome >= 2:
        game.advance("stay" if outcome == 2 else SOUNDS[target])
    else:
        game.last = game.clues.get(game.plugged, "") + " " + game.guide()
    return game


def recap(game):
    if game.won:
        return f"Your ticket reads {game.ending}. " + game.guide()
    found = [CAST[line][0] for line in game.clues]
    names = ", ".join(found) if found else "no one yet"
    return (f"You came back. Loop {game.loop}. You've reached {names}. "
            + (f"You're still through to {CAST[game.plugged][0]}. " if game.plugged else "")
            + game.guide())
