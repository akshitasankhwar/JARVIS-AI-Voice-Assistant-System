import io
import logging
import os
import re

import httpx
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from gtts import gTTS
from gtts.lang import tts_langs
from langdetect import DetectorFactory, LangDetectException, detect


# Load settings (GEMINI_API_KEY, GEMINI_MODEL) from the .env file
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-flash-latest"

# Models offered in the sidebar. The "-latest" names always point to Google's newest model.
MODEL_LABELS = {
    "gemini-flash-latest": "Gemini Flash (fast)",
    "gemini-flash-lite-latest": "Gemini Flash Lite (fastest)",
    "gemini-pro-latest": "Gemini Pro (smartest, slower)",
}
MODEL_OPTIONS = list(dict.fromkeys([GEMINI_MODEL, *MODEL_LABELS]))

# Languages the voice (gTTS) can speak, e.g. {"hi": "Hindi"}, and the reverse lookup
VOICE_LANGUAGES = tts_langs()
LANGUAGE_CODES = {name: code for code, name in VOICE_LANGUAGES.items()}
SAME_AS_MINE = "Same as mine"

# langdetect codes that gTTS spells differently
DETECTED_TO_VOICE = {"he": "iw", "zh-cn": "zh-CN", "zh-tw": "zh-TW"}

# Only the most recent messages are sent to Gemini, to keep requests small
MAX_HISTORY = 20

SUGGESTIONS = [
    "Explain black holes in simple words",
    "मुझे पायथन सीखने के तीन टिप्स दो",
    "¿Qué puedo cocinar con arroz y huevos?",
]

TRANSCRIBE_PROMPT = (
    "Transcribe this recording exactly as spoken, in the original language and script. "
    "Don't translate it and don't answer it. "
    "If there's no clear speech, reply with exactly: NO_SPEECH"
)

USER_AVATAR = ":material/person:"
ASSISTANT_AVATAR = ":material/smart_toy:"

# Make language detection give the same answer every time
DetectorFactory.seed = 0


# This is Logger for the application
LOG_DIR = "logs"
LOG_FILE_NAME = "application.log"

os.makedirs(LOG_DIR, exist_ok=True)

log_path = os.path.join(LOG_DIR,LOG_FILE_NAME)

logging.basicConfig(
    filename=log_path,
    format = "[ %(asctime)s ] %(name)s - %(levelname)s - %(message)s",
    level= logging.INFO
)



@st.cache_resource
def get_client():
    """Create the Gemini client once and reuse it on every rerun"""
    return genai.Client(api_key=GEMINI_API_KEY)



def transcribe(audio_bytes, mime_type, model):
    """This function turns a voice recording into text, in whatever language was spoken

    Returns:
        the transcript, or "" if no speech was heard
    """
    response = get_client().models.generate_content(
        model=model,
        contents=[types.Part.from_bytes(data=audio_bytes, mime_type=mime_type), TRANSCRIBE_PROMPT],
    )
    text = (response.text or "").strip()
    return "" if text == "NO_SPEECH" else text



def build_instructions(reply_language):
    """System instructions that tell Gemini who it is and which language to answer in"""
    if reply_language == SAME_AS_MINE:
        language_rule = "Always reply in the same language and script as the user's latest message."
    else:
        language_rule = f"Always reply in {reply_language}, whatever language the user writes or speaks in."

    return (
        "You are JARVIS, a friendly and helpful multilingual voice assistant. "
        "Your replies are shown as text and also read aloud, so keep them short and clear: "
        "a few sentences or a short list. Avoid tables and code blocks unless the user asks for them. "
        + language_rule
    )



def stream_reply(messages, model, reply_language):
    """Send the conversation to Gemini and yield the reply piece by piece"""
    history = messages[-MAX_HISTORY:]
    while history and history[0]["role"] == "assistant":
        history = history[1:]

    contents = [
        types.Content(
            role="user" if message["role"] == "user" else "model",
            parts=[types.Part.from_text(text=message["content"])],
        )
        for message in history
    ]
    stream = get_client().models.generate_content_stream(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=build_instructions(reply_language)),
    )
    for chunk in stream:
        if chunk.text:
            yield chunk.text



def to_plain_text(markdown):
    """Strip Markdown symbols so the voice doesn't read them out"""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", markdown)                     # [label](url) -> label
    text = re.sub(r"^\s*(#{1,6}|[-*+]|>)\s+", "", text, flags=re.MULTILINE)     # headings, bullets, quotes
    text = re.sub(r"[*`~]", "", text)                                          # bold, italics, code
    return text.strip()



def voice_language(text, reply_language):
    """Pick the language code the voice should use, or None if it can't speak that language"""
    if reply_language != SAME_AS_MINE:
        return LANGUAGE_CODES[reply_language]

    try:
        code = detect(text)
    except LangDetectException:
        return "en"

    code = DETECTED_TO_VOICE.get(code, code)
    return code if code in VOICE_LANGUAGES else None



def text_to_speech(text, lang):
    """This function converts text to an MP3 voice recording

    Returns:
        MP3 audio as bytes
    """
    buffer = io.BytesIO()
    gTTS(text=text, lang=lang).write_to_fp(buffer)
    return buffer.getvalue()



def friendly_error(error):
    """Turn an exception into a short message the user can act on"""
    if isinstance(error, errors.APIError):
        if "API key" in str(error):
            return "Your Gemini API key isn't valid. Check GEMINI_API_KEY in your .env file, then restart the app."
        if error.code == 404:
            return "That model isn't available. Pick another model in the sidebar."
        if error.code == 429:
            return "You've hit Gemini's usage limit. Wait a minute and try again, or pick another model in the sidebar."
        if error.code >= 500:
            return "Gemini is having trouble right now. Try again in a moment."
        return f"Gemini couldn't answer: {error.message}"

    if isinstance(error, httpx.HTTPError):
        return "Couldn't reach Gemini. Check your internet connection and try again."

    return "Something went wrong. See logs/application.log for details."



def render_details(message, index, autoplay=False):
    """Show the extras under a message: voice note label, audio player, download button"""
    if message.get("voice_input"):
        st.caption(":material/mic: Voice message")

    if message.get("audio"):
        st.audio(message["audio"], format="audio/mpeg", autoplay=autoplay)
        note_col, download_col = st.columns([3, 1], vertical_alignment="center")
        note_col.caption(message["note"])
        download_col.download_button(
            "Download",
            data=message["audio"],
            file_name=f"jarvis-reply-{index}.mp3",
            mime="audio/mpeg",
            icon=":material/download:",
            type="tertiary",
            on_click="ignore",
            key=f"download-{index}",
        )
    elif message.get("note"):
        st.caption(message["note"])



def render_message(message, index):
    avatar = USER_AVATAR if message["role"] == "user" else ASSISTANT_AVATAR
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])
        render_details(message, index)



def clear_chat():
    st.session_state.messages = []



def use_suggestion():
    """When a suggestion is clicked, send it as the next message"""
    st.session_state.pending_prompt = st.session_state.suggestion
    st.session_state.suggestion = None



def render_sidebar():
    """Settings panel

    Returns:
        reply_language, speak, autoplay, model
    """
    with st.sidebar:
        st.header(":material/tune: Settings")

        reply_language = st.selectbox(
            "Reply language",
            [SAME_AS_MINE, *sorted(LANGUAGE_CODES)],
            help="Pick a language to always get answers in it, for example to translate what you say.",
        )
        speak = st.toggle("Speak replies", value=True)
        autoplay = st.toggle("Autoplay voice", value=True, disabled=not speak)
        model = st.selectbox("Model", MODEL_OPTIONS, format_func=lambda name: MODEL_LABELS.get(name, name))

        st.divider()
        st.button("Clear chat", icon=":material/delete:", on_click=clear_chat, width="stretch")

    return reply_language, speak, autoplay, model



def answer(text, voice_input, model, reply_language, speak, autoplay):
    """Show the user's message, stream Gemini's reply, and add the voice version"""
    messages = st.session_state.messages
    messages.append({"role": "user", "content": text, "voice_input": voice_input})
    render_message(messages[-1], len(messages) - 1)

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        try:
            reply = st.write_stream(stream_reply(messages, model, reply_language))
        except Exception as error:
            logging.exception("Gemini reply failed")
            messages.pop()
            st.error(friendly_error(error))
            return

        if not reply:
            messages.pop()
            st.warning("Gemini didn't send an answer. Try asking in a different way.")
            return

        message = {"role": "assistant", "content": reply}

        if speak:
            lang = voice_language(f"{text}\n{reply}", reply_language)
            if lang is None:
                message["note"] = "The voice can't speak this language, so this reply is text only."
            else:
                try:
                    with st.spinner("Recording the voice reply..."):
                        message["audio"] = text_to_speech(to_plain_text(reply), lang)
                    message["note"] = f"Spoken in {VOICE_LANGUAGES[lang]}"
                except Exception:
                    logging.exception("Text to speech failed")
                    message["note"] = "Couldn't create the voice reply. Check your internet connection."

        messages.append(message)
        render_details(message, len(messages) - 1, autoplay=autoplay)



def main():
    st.set_page_config(page_title="JARVIS Multilingual Assistant", page_icon=":material/smart_toy:")

    st.title("JARVIS")
    st.caption("Your multilingual AI assistant. Type or speak in any language.")

    if not GEMINI_API_KEY:
        st.error("GEMINI_API_KEY is not set. Copy .env.example to .env and add your Gemini API key.")
        st.stop()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    reply_language, speak, autoplay, model = render_sidebar()

    submission = st.chat_input("Type a message or tap the mic", accept_audio=True)
    pending_prompt = st.session_state.pop("pending_prompt", None)

    for index, message in enumerate(st.session_state.messages):
        render_message(message, index)

    if not st.session_state.messages and not submission and not pending_prompt:
        st.subheader("How can I help?")
        st.pills("Try asking", SUGGESTIONS, key="suggestion", on_change=use_suggestion)

    text, voice_input = pending_prompt, False

    if submission and submission.audio:
        voice_input = True
        with st.spinner("Listening to your message..."):
            try:
                text = transcribe(submission.audio.getvalue(), submission.audio.type or "audio/wav", model)
            except Exception as error:
                logging.exception("Transcription failed")
                st.error(friendly_error(error))
                return
        if not text:
            st.warning("I couldn't hear anything. Try again and speak close to the mic.")
            return
    elif submission and submission.text.strip():
        text = submission.text.strip()

    if text:
        answer(text, voice_input, model, reply_language, speak, autoplay)



if __name__ == "__main__":
    main()
