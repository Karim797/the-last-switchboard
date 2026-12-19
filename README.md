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
Open http://127.0.0.1:8000 and click Enable voice for browser speech synthesis if available. Practice accepts typed commands, keypad digits and push-to-talk in supported browsers. Browser speech recognition may use the browser provider’s servers. Practice uses local rules and a separate puzzle per tab. Twilio handles the telephone experience. Browser and telephone games are independent.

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
   - OPENAI_API_KEY for AI dialogue on phone calls
   - OPENAI_MODEL optional, defaults to gpt-4o-mini. Use a Chat Completions model supporting JSON object responses.
3. Enable ConversationRelay in the Twilio Console, accept required onboarding terms and use a voice-enabled number. Configure its incoming voice webhook as HTTPS POST to https://your-actual-host/voice. Do not redirect this URL. No outbound calls are initiated by the app. Check provider balances, usage alerts and inbound reachability from a different phone before publishing. Trial restrictions may prevent judges from testing.
4. Call the number. Ask Ada an original question like "How would you recognize May after all these years?" Check that the response is specific and that API usage appears in your provider dashboard. A stock reply may mean fallback. Interrupt with "Connect the carriage." Test 0, then tower, 0, ledger, 0, then speak the correct color. Verify the 12:01 ending. Call again, check for a fresh puzzle. Keep the service available through judging.
5. If Twilio returns 403, verify the exact public URL and account token. A browser GET on /voice is not a valid test. For a relay connection failure check WSS proxy support and one-worker configuration. Check Twilio Debugger for account or voice errors.

## Architecture
Caller → Twilio Voice → signed POST /voice → one-use WebSocket ticket → ConversationRelay speech/DTMF → FastAPI → intent and short in-character lines via OpenAI → deterministic story engine → text tokens → Twilio speech. Interrupts cancel pending inference. Keys skip inference. A model cannot directly write puzzle state. The switchboard controls clue text, route validation and endings. Model errors use a limited English parser. No audio recordings or database. Spoken content passes through Twilio and transcripts go to OpenAI when configured. Use fictional details. Apply hosting limits and provider budgets before sharing.

Tests cover 108 combinations, concurrent isolation, signed webhook, ticket replay, simulated relay messages, mocked model and timeout. Live telephony, live model, Docker deployment and actual latency still require verification. No real phone call has been verified yet. Browser chimes and speech controls are separate from the telephone audio.

Rules: https://twilio.devpost.com/rules
Onboarding: https://www.twilio.com/docs/voice/conversationrelay/onboarding
