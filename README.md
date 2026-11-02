# JARVIS AI Voice Assistant System

A Python voice assistant inspired by JARVIS from Iron Man. The project contains **two independent apps**:

| App | Entry point | What it does |
|-----|-------------|--------------|
| **JARVIS CLI Voice Assistant** | `main.py` | Runs in the terminal, listens to voice commands, and opens apps, plays music, searches Wikipedia, tells jokes, and more. |
| **Multilingual AI Assistant** | `Multilingual AI Assistant/main.py` | A Streamlit chat app. You type or speak in any language, and Google Gemini answers in text and reads the answer aloud in the same language. |

![Architecture](architecture.jpg)

---

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| **Windows 10 / 11** | The CLI assistant uses the Windows SAPI5 voice and launches `calc.exe`, `notepad.exe` and `cmd.exe`. |
| **Python 3.10 – 3.13** (3.11 recommended) | The CLI assistant needs PyAudio, which has no Windows build for Python 3.14 yet, so `pip install -r requirements.txt` fails on 3.14. Check your version with `python --version`. |
| **Microphone and speakers** | For the CLI, set your microphone as the default input device in Windows Sound settings. The web app records through your browser and asks for microphone permission. |
| **Internet connection** | Speech recognition (Google Web Speech), Wikipedia, Gemini and gTTS are all online services. |
| **Gemini API key** | Needed only for the Multilingual AI Assistant. It's free at [Google AI Studio](https://aistudio.google.com/app/apikey). |

---

## Run it locally

### 1. Clone the repository

```powershell
git clone https://github.com/<your-username>/JARVIS-AI-Voice-Assistant-System.git
cd JARVIS-AI-Voice-Assistant-System
```

### 2. Create and activate a Python environment

Pick **one** of the two options below.

**Option A: venv** (Python from [python.org](https://www.python.org/downloads/))

```powershell
py -3.11 -m venv venv
venv\Scripts\activate
```

**Option B: conda** (Anaconda / Miniconda)

```powershell
conda create -n jarvis python=3.11 -y
conda activate jarvis
```

Once the environment is active, your prompt starts with `(venv)` or `(jarvis)`.

### 3. Install the dependencies

```powershell
pip install -r requirements.txt
pip install -r "Multilingual AI Assistant/requirements.txt"
```

The first file is for the CLI assistant and the second is for the web app. Install both if you want to run both apps. They can share one environment.

### 4. Create your `.env` file

Copy the example file and fill in your values. The `.env` file must be in the project root, next to `.env.example`.

```powershell
# PowerShell
Copy-Item .env.example .env

# Command Prompt
copy .env.example .env

# macOS / Linux / Git Bash
cp .env.example .env
```

Then open `.env` and replace `your-gemini-api-key-here` with your real key. `.env` is listed in `.gitignore`, so your key is never committed.

### 5a. Run the JARVIS CLI Voice Assistant

```powershell
python main.py
```

JARVIS greets you. When the terminal shows `Listening...`, speak a command, for example *"what's the time"* or *"play music"*. Say **"exit"** to quit.

### 5b. Run the Multilingual AI Assistant (web app)

```powershell
streamlit run "Multilingual AI Assistant/main.py"
```

Your browser opens at **http://localhost:8501**. Then:

- **Type:** write a message in the box at the bottom and press `Enter`.
- **Speak:** click the microphone icon in the box and allow microphone access when your browser asks. Speak, then stop the recording to send it.

JARVIS answers in text and reads the answer aloud in the same language you used. It remembers the conversation, so you can ask follow-up questions. Press `Ctrl+C` in the terminal to stop the server.

Use the **sidebar** to:

- **Reply language:** always get answers in one language, for example to translate what you say. The default, *Same as mine*, replies in your language.
- **Speak replies / Autoplay voice:** turn the voice reply on or off.
- **Model:** switch between Gemini Flash, Flash Lite and Pro.
- **Clear chat:** start a new conversation.

> **Note:** Run `streamlit` from the project root, as shown above, so it picks up the dark JARVIS theme in `.streamlit/config.toml`. Open the app at `http://localhost:8501`. Browsers block the microphone on the *Network URL* that Streamlit also prints, because that address isn't HTTPS.

---

## Environment variables

All settings live in `.env`. See [`.env.example`](.env.example) for a template.

| Variable | Used by | Required | Default | Description |
|----------|---------|----------|---------|-------------|
| `GEMINI_API_KEY` | Multilingual AI Assistant | **Yes** | — | Your Google Gemini API key. |
| `GEMINI_MODEL` | Multilingual AI Assistant | No | `gemini-flash-latest` | Model selected when the app opens. You can switch models in the sidebar. |
| `MUSIC_DIR` | JARVIS CLI | No | `music/` in this project | Folder that JARVIS picks a random song from when you say "play music". |

---

## Voice commands (JARVIS CLI)

| Say something containing… | JARVIS will… |
|---------------------------|--------------|
| `time` | Tell you the current time |
| `name` | Introduce itself |
| `how are you` | Give a status reply |
| `who made you` | Tell you its creator |
| `thank you` | Reply politely |
| `music` / `play music` | Play a random song from `MUSIC_DIR` |
| `calculator` | Open Windows Calculator |
| `open notepad` | Open Notepad |
| `open terminal` / `open cmd` | Open Command Prompt |
| `open google` | Open Google in your browser |
| `open facebook` | Open Facebook in your browser |
| `youtube <search>` | Search YouTube |
| `calendar` | Open Google Calendar |
| `joke` | Tell a programming joke |
| `wikipedia <topic>` | Read a 2-sentence Wikipedia summary |
| `exit` | Say goodbye and quit |

---

## Project structure

```
JARVIS-AI-Voice-Assistant-System/
├── main.py                          # App 1: JARVIS CLI Voice Assistant
├── requirements.txt                 # Dependencies for App 1
├── .env.example                     # Template for your .env file
├── .streamlit/config.toml           # Dark JARVIS theme for the web app
├── music/                           # Sample songs for "play music"
├── logs/application.log             # Log file (created automatically)
├── architecture.jpg                 # Architecture diagram
├── project_draft.md                 # Detailed project write-up
└── Multilingual AI Assistant/
    ├── main.py                      # App 2: Streamlit + Gemini web app
    └── requirements.txt             # Dependencies for App 2
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `pip install pyaudio` fails or asks for *Microsoft Visual C++ 14.0* | Your Python version has no PyAudio build (for example, Python 3.14). Recreate the environment with Python 3.11 (step 2). |
| PowerShell says *running scripts is disabled on this system* when you activate the venv | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (this applies to the current window only), then activate again. You can also use Command Prompt instead. |
| `streamlit` or `python` is *not recognized* | Your environment isn't active. Repeat the activate command from step 2, or use `python -m streamlit run "Multilingual AI Assistant/main.py"`. |
| The web app shows *GEMINI_API_KEY is not set* | `.env` is missing, in the wrong folder, or the key is empty. Fix it (step 4) and restart `streamlit`. |
| The web app says *That model isn't available* | Pick another model in the sidebar, or set `GEMINI_MODEL` in `.env` to a current model from [Google's model list](https://ai.google.dev/gemini-api/docs/models). |
| The web app says *You've hit Gemini's usage limit* | The free tier has per-minute and per-day limits. Wait a minute, or switch to *Gemini Flash Lite* in the sidebar. |
| The microphone icon doesn't record | Allow microphone access for the page (click the icon at the left of the address bar). Make sure you opened `http://localhost:8501`, not the *Network URL*. |
| JARVIS keeps saying *"Say that again please"* | Check that your microphone is the default input device and isn't muted, that you have internet, and speak after `Listening...` appears. |
| *"Sorry sir, I could not find your music folder"* | Check the `MUSIC_DIR` path in `.env`, or comment the line out to use the bundled `music/` folder. |

---

## Optional: build a standalone `.exe`

```powershell
pip install pyinstaller
pyinstaller --onefile main.py
```

The executable is written to `dist\main.exe`. Run it from a folder that contains your `.env` file. Also set `MUSIC_DIR` in `.env`, because the bundled `music/` folder isn't packed into the `.exe`.
