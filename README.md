# The Last Switchboard
A telephone mystery for Twilio Voice AI • Track 2, The Voice-First NPC

At 11:59 every night, Ada can patch just one line before midnight. Her sister May is on the train that disappears. You remember what Ada forgets. Follow a sound to a landmark to a track, then move the points to break the loop.

## Try it locally
Use Python 3.12. In PowerShell open the extracted project directory and run:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest -v
    .\.venv\Scripts\python.exe -m uvicorn app:app --no-access-log

On macOS/Linux use python3.12 -m venv .venv and replace the Windows Python path with .venv/bin/python.
Open http://127.0.0.1:8000 and click Enable voice for browser speech synthesis if available. Practice uses typed commands or keypad and local rules, with a separate puzzle per tab. The real microphone experience is on the phone line. Browser and telephone games are independent.

## Solve one run
1. Press 1 (carriage). Write down the sound. Press 0 to rewind.
2. Press 2 (tower). Match the sound to its landmark. Press 0.
3. Press 3 (ledger). Match that landmark to the route color. Press 0.
4. Choose 4 red, 5 blue or 6 green. Seven repeats, eight gives help, nine starts over. Wrong guesses rewind with clues retained. Revisit any line after rewinding. The clock is turn-based. Each connection lasts up to ten minutes.

## Deploy on Render
1. Push these files at the root of a public repository, including LICENSE. Never add tokens. Create a Render Web Service from the main branch using Docker, port 8000, one replica and one worker. The provided Render HTTPS address supports WebSockets. Free services can sleep, so open the page before testing an incoming call. Use a dedicated domain and avoid logging relay paths (short-lived tickets). In-memory state is intentionally scoped to one instance.
2. Set runtime secrets in Render → Environment and deploy:
   - PUBLIC_URL=https://your-actual-host (no path). Optional on Render when RENDER_EXTERNAL_URL is available.
   - TWILIO_AUTH_TOKEN from the Twilio account that owns the number
   - OPENAI_API_KEY for AI dialogue on phone calls
   - OPENAI_MODEL optional, defaults to gpt-4o-mini. Use a Chat Completions model supporting JSON object responses.
3. Enable ConversationRelay in the Twilio Console, accept required onboarding terms and use a voice-enabled number. Configure its incoming voice webhook as HTTPS POST to https://your-actual-host/voice. Do not redirect this URL. No outbound calls are initiated by the app. Check provider balances, usage alerts and inbound reachability from a different phone before publishing. Trial restrictions may prevent judges from testing.
4. Call the number. Ask Ada an original question like "How would you recognize May after all these years?" Check that the response is specific and that API usage appears in your provider dashboard. A stock reply may mean fallback. Interrupt with "Connect the carriage." Test 0, then tower, 0, ledger, 0, then speak the correct color. Verify the 12:01 ending. Call again, check for a fresh puzzle. Keep the service available through judging.
5. If Twilio returns 403, verify the exact public URL and account token. A browser GET on /voice is not a valid test. For a relay connection failure check WSS proxy support and one-worker configuration. Check Twilio Debugger for account or voice errors.

## Architecture
Caller → Twilio Voice → signed POST /voice → one-use WebSocket ticket → ConversationRelay speech/DTMF → FastAPI → intent and short in-character lines via OpenAI → deterministic story engine → text tokens → Twilio speech. Interrupts cancel pending inference. Keys skip inference. A model cannot directly write puzzle state. The switchboard controls clue text, route validation and endings. Model errors use a limited English parser. No audio recordings or database. Spoken content passes through Twilio and transcripts go to OpenAI when configured. Use fictional details. Apply hosting limits and provider budgets before sharing.

Tests cover 108 combinations, concurrent isolation, signed webhook, ticket replay, simulated relay messages, mocked model and timeout. Live telephony, live model, Docker deployment and actual latency still require verification. No real call has been made in the supplied test environment.

Rules: https://twilio.devpost.com/rules
Onboarding: https://www.twilio.com/docs/voice/conversationrelay/onboarding
