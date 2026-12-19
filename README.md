# The Last Switchboard
[Play the browser rehearsal](https://switchboard-production-b56d65d8.up.railway.app)

A telephone mystery for Twilio Voice AI • Track 2, The Voice-First NPC

At 11:59 every night, Ada can patch just one line before midnight. Her sister May is on the train that disappears. You remember what Ada forgets. Follow a sound to a landmark to a track, then move the points to break the loop.

## Try it locally
Use Python 3.12. In PowerShell open the extracted project directory and run:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest -v
    .\.venv\Scripts\python.exe -m uvicorn app:app --no-access-log

On macOS/Linux use python3.12 -m venv .venv and replace the Windows Python path with .venv/bin/python.
Open http://127.0.0.1:8000 and click Enable voice for browser speech synthesis if available. Practice accepts typed commands, keypad digits and push-to-talk in supported browsers. Browser speech recognition may use the browser provider’s servers. Practice uses the same local dialogue model and a separate puzzle per tab. Twilio handles the telephone experience. Each session starts independently unless you restore a ticket.

## Four voices, one switchboard
Ada runs the board. Call May in the carriage, Ellis in the tower or Iris at the ledger by name or digit. Ask “Who are you?” while patched in. Seven repeats the actual clue. Zero returns to Ada before the final choice. The phone uses per-token language selection with four Google voice configurations. Browser voices depend on the installed speech engine and use different pitch and speed profiles.

## Return tickets and redial
On the phone, press * to hear a ten-digit game ticket. On another call, press # and enter ten digits. Press # again to cancel entry. The browser shows the same ticket format and offers Continue saved game on reload using local storage. Tickets work across channels and deploys. Each represents a snapshot, so use the latest ticket. They contain only puzzle state, with a transcription check digit. Counters saturate at 99 on restore. A ticket grants no account access.

Signed inbound calls with a usable caller ID automatically resume the last game on that number for up to 24 hours of inactivity. Shared numbers share game progress. The process keeps a bounded cache of keyed identifiers and game tickets. Hidden numbers require a ticket. Restarting the service clears automatic redial memory. Press 9 to clear the current number's checkpoint and start again. The game does not store audio or transcripts in checkpoints.

## Solve one run
1. Press 1 (carriage). Write down the sound. Press 0 to rewind.
2. Press 2 (tower). Match the sound to its landmark. Press 0.
3. Press 3 (ledger). Match that landmark to the route color. Press 0.
4. Choose 4 red, 5 blue or 6 green.
5. May is safe. Recall the carriage sound to free Ada (1 whistle, 2 bell, 3 drum), or press 0 to leave her at the switchboard. Seven repeats, eight gives help, nine starts over. Wrong guesses rewind with clues retained. Revisit any line after rewinding. The clock is turn-based. Each connection lasts up to ten minutes.

## Deploy on Railway
1. Connect the main branch as a Docker service, generate a Railway domain targeting port 8000 and use one replica and one worker.
2. Set secrets in Railway → Variables. PUBLIC_URL is optional with RAILWAY_PUBLIC_DOMAIN.
   - TWILIO_AUTH_TOKEN from the Twilio account that owns the number
3. Enable ConversationRelay in the Twilio Console, accept required onboarding terms and use a voice-enabled number. Configure its incoming voice webhook as HTTPS POST to https://your-actual-host/voice. Do not redirect this URL. No outbound calls are initiated by the app. Check provider balances, usage alerts and inbound reachability from a different phone before publishing. Trial restrictions may prevent judges from testing.
4. Call the number. Ask Ada an original question like "How would you recognize May?" Listen for Ada describing May knocking twice. Interrupt with "Connect the carriage." Test 0, then tower, 0, ledger, 0, then speak the correct color. Verify the 12:01 ending. Call again, check for a fresh puzzle. Keep the service available through judging.
5. If Twilio returns 403, verify the exact public URL and account token. A browser GET on /voice is not a valid test. For a relay connection failure check WSS proxy support and one-worker configuration. Check Twilio Debugger for account or voice errors.

## Architecture
Caller → Twilio Voice → signed POST /voice → one-use WebSocket ticket → ConversationRelay speech/DTMF → FastAPI → intent and short in-character lines via local TF-IDF nearest-neighbor retrieval → deterministic story engine → text tokens → Twilio speech. Interrupts cancel pending inference. Keys skip inference. A model cannot directly write puzzle state. The switchboard controls clue text, route validation and endings. The classifier in dialogue.py fits English examples at startup and retrieves authored responses for each character. Explicit commands and fallback rules handle common actions. No GPU, model download, or external language API is needed. Unknown questions can get a generic response. No audio recordings or database. Spoken content passes through Twilio and the application processes transcripts in memory. Use fictional details. Apply hosting limits and provider budgets before sharing.

Tests cover 108 combinations, concurrent isolation, signed webhook, ticket replay, simulated relay messages, local intent and character selection. Live telephony and actual call latency still require verification. No real phone call has been verified yet. Browser chimes and speech controls are separate from the telephone audio.

Rules: https://twilio.devpost.com/rules
Onboarding: https://www.twilio.com/docs/voice/conversationrelay/onboarding
