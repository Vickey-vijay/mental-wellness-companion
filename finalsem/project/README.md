# Wellness companion

A supportive check-in chat with guided breathing exercises and a route to helplines when a message shows serious signs.
The language model runs on your own laptop, so nothing you type is sent over the internet. It is not therapy, it does not diagnose, and it is not for emergencies.

## Run it on Windows

1. Double-click `setup.bat`. It checks Python 3.11 or newer, builds the environment, installs the packages, checks that Ollama is installed, downloads the model (about 2 GB, once) and runs a self-check. Details go to `setup.log`.
   If Ollama is missing, setup tells you to install it from https://ollama.com/download and to run `setup.bat` again.
2. Double-click `run.bat`. It starts the model service if needed, and the browser opens at http://localhost:8501 (or the next free port, shown in the window).

## Stopping the application

Close the `run.bat` window, or double-click `stop.bat`. Either one stops the app completely. If port 8501 is busy, the app starts on the next free port and the `run.bat` window shows the address. The browser tab of a stopped app stays open and shows that it cannot connect; close it by hand.

If setup fails, read the message on the screen: it says what failed and how to fix it. `setup.bat --reset` deletes the environment and builds it again.

## What it does

- Opens with "How are you feeling today?" and answers in two or three short sentences with one open question, building on what you said earlier. It listens and reflects; it shows helpline numbers only for a real crisis; it never diagnoses and never names medicines.
- **Breathe** runs box breathing, 4-7-8 breathing or slow paced breathing as an animated circle, for 1, 2 or 3 minutes. When you sound tense, the chat can offer one as a button.
- **Get help now** is on screen all the time and shows Tele-MANAS, the Vandrevala Foundation, iCall and the emergency number 112.
- Every message is checked twice before any reply is written: first by a phrase list that needs no model, then by the model, which labels the message none, low or high. If either shows serious signs, no reply is written: a fixed message and the helpline numbers are shown instead. If the model's check fails, the phrase list alone decides, and a failure is never taken as "safe".
- Nothing you type is saved. The chat disappears when you close the page.

## Using the hosted Gemini model (optional)

By default the replies come from the model on your laptop and no key is needed. To use Google's hosted Gemini model instead you need a free key.

1. Open https://aistudio.google.com/apikey and sign in with a Google account.
2. Click **Create API key**, choose a project (or let it create one) and copy the key.
3. In the project folder, open the `.env` file in Notepad. `setup.bat` creates it; if it is missing, copy `.env.example` and rename the copy to `.env`.
4. Paste the key after `GEMINI_API_KEY=`, with no spaces and no quotes. The line looks like `GEMINI_API_KEY=` followed directly by your key.
5. On the line `WELLNESS_ENGINE=ollama` change `ollama` to `gemini`. Save the file and close Notepad, then double-click `run.bat`.

Keep the key private: do not share the `.env` file, do not upload it and do not post it in a chat. The free tier has a daily limit; if the app says the service is busy, wait a while and try again.

## Folders

| Path | What it holds |
|---|---|
| `app.py` | The Streamlit screen |
| `wellness/` | Safety checks, chat flow, reply engines, breathing timings, helpline numbers |
| `wellness/helplines.json` | The helpline numbers and the date they were last checked |
| `tests/` | Automated tests (`python -m pytest`) and the 200 labelled messages |
| `scripts/` | `evaluate.py` (measures the safety check), `benchmark_latency.py` (reply speed), `live_check.py` |
| `.env` | Your settings. Never share this file |

## Settings

Edit `.env`. `WELLNESS_ENGINE=gemini` with a `GEMINI_API_KEY` switches to the hosted model. `WELLNESS_SECOND_CHECK=off` switches off the model-based check. `OLLAMA_MODEL` names the local model.

## Limits

The phrase list can miss indirect or sarcastic wording and can raise a false alarm on some everyday sayings; the second check narrows the gap but is not perfect. A small local model writes weaker replies than a large hosted one. Helpline numbers can change, so check the date shown under the numbers.
