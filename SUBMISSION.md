# The Last Switchboard

**Track 2 · The Voice-First NPC**

**Elevator pitch**

At 11:59, a railway operator can connect one line before her sister’s train disappears. Rewind the minute, follow four voices and decide who makes it to 12:01.

## Inspiration

What if hanging up were a move in a game? An old switchboard gives the player a reason to listen carefully. You can reach only one person before midnight, and the next time the operator answers, she may have forgotten you.

## What it does

Blackwater station, 1936. Ada is working the night shift. Her sister May is on a missing train. May can hear a sound through the carriage window. Ellis in the signal tower knows where it came from. Iris keeps the ledger that connects places to tracks.

You choose whom to call first. Zero rewinds the minute. A whistle might mean the orchard in one game and the mill in another. When the train finally arrives, a second ticket turns up. The keys that once connected people now stand for sounds. Do you remember the first thing May told you?

## How I built it

The telephone path uses Twilio Programmable Voice and ConversationRelay. FastAPI validates the incoming webhook and issues a single-use WebSocket ticket. A local TF-IDF nearest-neighbor model matches spoken requests to example phrases. Each character has a different authored response to the same concern. Ask all four if they are scared. The keypad goes straight to the game. Interruptions cancel pending model work.

Python owns the shuffled evidence, checks the route and selects the ending. A ten-digit ticket encodes progress and includes a check digit. Callers with a usable caller ID can resume through a short-lived server cache. Browser practice uses the same story engine and the same local dialogue model.

## Challenges

Ada needs to forget while the player remembers. Keeping the clues separate from the dialogue solved two problems at once. A rewind can reset the conversation without losing evidence, and a dialogue response cannot change the correct track.

## Accomplishments

Three sounds and two independent permutations produce 108 puzzle layouts. Automated tests exercise the puzzle, save tickets, isolated sessions and simulated call handling. A browser playthrough survived a reload and reached 12:01 in four loops with zero misses.

## What I learned

A single button can tell a story. For most of the game, zero buys another attempt. At the end, pressing it means leaving Ada behind. That choice gives a familiar action a consequence the player can hear.

## What's next

Test with players who use only the keypad, measure how quickly characters yield when interrupted and tune the spoken clues for noisy calls.

## Development disclosure

OpenAI ChatGPT/Codex assisted with concept development, implementation, tests, documentation and presentation materials. The browser preview demonstrates local gameplay. Live phone verification is pending.

## Built with

Python, FastAPI, WebSockets, Twilio Programmable Voice, ConversationRelay, TF-IDF, JavaScript, Web Speech API, Docker, Railway.

## Links

- Browser practice: https://switchboard-production-b56d65d8.up.railway.app/
- Source: https://github.com/Karim797/the-last-switchboard

## Judge instructions

Start with 9 for a new game. Reach May with 1 and remember the sound. Press 0 then 2 to find its landmark. Press 0 then 3 to find the matching track. Press 0 and choose red (4), blue (5) or green (6). Listen for the second ticket. Choose whistle (1), bell (2), drum (3) or leave Ada at the station (0). Use 7 to repeat and 8 for help.

For a reproducible browser example, enter 1077201008 in the return ticket field and press Restore. Press 7 to hear May's clue again. Follow 0, 2, 0, 3, 0, 5, 1. The clock should reach 12:01. The same sequence may fail on a fresh layout.
