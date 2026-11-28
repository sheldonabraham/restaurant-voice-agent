# Bella's: AI Restaurant Phone Agent

A voice agent that answers the phone for an Italian restaurant. It takes table bookings, answers menu and allergen questions, and hands over to a member of staff when it should. The agent is called Marco and speaks English with an Italian accent.

"Bella's" is an anonymised restaurant. The menu, opening hours and booking rules are based on a real restaurant where I work, but no real customer data or booking systems are used.

## Demo (about 2 minutes)

[![Watch the demo: booking a table with Marco](docs/media/bellas-voice-agent-demo-thumbnail.png)](docs/media/bellas-voice-agent-demo.mp4)

*Click the image to watch. The demo shows a booking taken by voice, with every tool call the agent makes shown under its reply.*

## What it does

- **Takes bookings one question at a time:** day and time, party size, availability check, name, anything we should know, then a read-back and confirmation.
- **Follows the real rules:** closed on Mondays and Christmas Day, open 3pm to 9pm, online bookings up to 8 people. Larger parties are handed to a manager.
- **Changes and cancels bookings** after checking the caller's name, and never reads out other customers' bookings.
- **Answers allergen questions only from verified data.** If a dish has not been confirmed with the kitchen, it says so instead of guessing, and always gives the cross-contamination warning.
- **Answers common questions** (parking, payment, vegan options, children, takeaway and so on) from a staff-written FAQ, and says "I'll check with the team" for anything it does not know.

## How it works

```
Caller's voice ──► Whisper (speech to text)
                     │
                     ▼
               LLM with tools (gpt-oss-120b on Groq)
                     │  check_availability, create_booking, modify_booking,
                     │  cancel_booking, find_booking, search_menu,
                     │  get_allergens, faq, restaurant_info, transfer_to_human
                     ▼
               SQLite (tables, bookings, handovers)
                     │
                     ▼
Marco's reply ──► browser voice (Italian accent) or Groq text to speech
```

- **Python, FastAPI** for the server, plain HTML and JavaScript for the call screen.
- **The rules live in code, not in the prompt.** The booking tools refuse past dates, closed days, times outside opening hours and oversized parties, so the model cannot talk its way around them.
- **Guard rails on replies:** one question per reply, no stage directions or filler text, no availability given before a party size is known.

## Testing

`eval/scenarios.py` holds 98 scripted phone calls covering normal bookings, changes, cancellations, privacy, allergens, FAQs, awkward callers and failure cases. Each call is checked automatically: which tools were called and with what arguments, whether a booking was made, whether a handover happened, what the agent must and must not say, and that it only asks one question at a time.

Unit tests for the tools, the agent loop and the server are in `tests/`.

## Run it yourself

You need Windows, Python and a free [Groq](https://console.groq.com) API key.

1. Double-click `RUN_VOICE.bat`. The first run creates a Python environment and installs the requirements.
2. Paste your Groq key when asked (right-click to paste). It stays hidden and is never saved.
3. Edge opens http://localhost:8000 (Edge has the Italian voices). Allow the microphone, then hold the button and talk, or type.

To run the scripted test calls, use `RUN_TEST_CALLS.bat`. It stops when it reaches Groq's free daily limit and carries on from where it left off the next time you run it.

## Built by

Sheldon Abraham
