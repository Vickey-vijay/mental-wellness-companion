# AI Mental Wellness Companion

A supportive check-in chat with guided breathing exercises and a route to helplines when a message shows serious signs. It listens, it never diagnoses, and it is not for emergencies. A small language model runs on your own laptop, so nothing you type is sent over the internet.

## Run the complete application (Windows)

1. Install Ollama once from https://ollama.com/download
2. Double-click `finalsem\project\setup.bat`. It checks Python 3.11 or newer, builds the environment, installs the packages, downloads the model (about 2 GB) and runs a self-check. Details go to `setup.log`.
3. Double-click `finalsem\project\run.bat`. The browser opens at http://localhost:8501
4. To stop the application close the `run.bat` window or double-click `stop.bat`.

The full instructions, settings and limits are in `finalsem\project\README.md`.

## What is in this repository

| Folder | What it holds |
|---|---|
| `midsem\project\` | The application as it stood at the progress review (hosted model, phrase-list safety check, box breathing) |
| `finalsem\project\` | The complete application: local model, two safety checks, three breathing exercises, 200-message evaluation |

## Tests

From either project folder, after `setup.bat`:

```
.venv\Scripts\python.exe -m pytest
```

The complete application has 223 tests. `scripts\evaluate.py` measures the safety checks on the 200 labelled messages in `tests\data\eval_200.csv`.
