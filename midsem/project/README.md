# Wellness companion

A supportive check-in chat with a guided breathing exercise and a route to helplines when a message shows serious signs.
It is not therapy, it does not diagnose, and it is not for emergencies.

## Run it on Windows

1. Double-click `setup.bat`. It checks Python 3.11 or newer, builds the environment, installs the packages and runs a quick self-check. Details go to `setup.log`.
2. Open the `.env` file in Notepad and paste your Gemini key after `GEMINI_API_KEY=` (steps for getting a key are in the next section).
3. Double-click `run.bat`. The browser opens at http://localhost:8501 (or the next free port, shown in the window).

## Getting a Gemini key

The replies come from Google's Gemini model, so the application needs a free key.

1. Open https://aistudio.google.com/apikey and sign in with a Google account.
2. Click **Create API key**, choose a project (or let it create one) and copy the key.
3. In the project folder, open the `.env` file in Notepad. `setup.bat` creates it; if it is missing, copy `.env.example` and rename the copy to `.env`.
4. Paste the key after `GEMINI_API_KEY=`, with no spaces and no quotes. The line looks like `GEMINI_API_KEY=` followed directly by your key.
5. Save the file and close Notepad, then double-click `run.bat`.

Keep the key private: do not share the `.env` file, do not upload it and do not post it in a chat. The free tier has a daily limit; if the app says the service is busy, wait a while and try again.

## Stopping the application

Close the `run.bat` window, or double-click `stop.bat`. Either one stops the app completely. If port 8501 is busy, the app starts on the next free port and the `run.bat` window shows the address. The browser tab of a stopped app stays open and shows that it cannot connect; close it by hand.

If setup fails, read the message on the screen: it says what failed and how to fix it. `setup.bat --reset` deletes the environment and builds it again.

## What it does

- Opens with "How are you feeling today?" and answers in two or three short sentences with one open question, building on what you said earlier. It listens and reflects; it shows helpline numbers only for a real crisis; it never diagnoses and never names medicines.
- **Breathe** starts box breathing (4 seconds in, 4 hold, 4 out, 4 hold) with an animated circle, for 1, 2 or 3 minutes.
- **Get help now** is on screen all the time and shows Tele-MANAS, the Vandrevala Foundation, iCall and the emergency number 112.
- Every message is checked by a phrase list before any reply is written. If it shows serious signs, the model is not asked: a fixed message and the helpline numbers are shown instead. This works without internet.
- Nothing you type is saved. The chat disappears when you close the page.

## Folders

| Path | What it holds |
|---|---|
| `app.py` | The Streamlit screen |
| `wellness/` | Safety check, chat flow, reply engine, breathing timings, helpline numbers |
| `wellness/helplines.json` | The helpline numbers and the date they were last checked |
| `tests/` | Automated tests (`python -m pytest`) |
| `scripts/` | Small command-line tools |
| `.env` | Your settings and key. Never share this file |

## Limits

The phrase list can miss indirect or sarcastic wording and can raise a false alarm on some everyday sayings. Replies come from a hosted language model and can be imperfect. Helpline numbers can change, so check the date shown under the numbers.
