from typing import Dict

import requests
import streamlit as st

TRANSCRIBE_URL = st.secrets["MODAL_TRANSCRIBE_URL"]
CHAT_URL = st.secrets["MODAL_CHAT_URL"]
REQUEST_TIMEOUT = 120


def transcribe_audio(audio_bytes: bytes) -> Dict:
    files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
    response = requests.post(TRANSCRIBE_URL, files=files, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def chat_with_bot(message: str, mode: str) -> Dict:
    payload = {"message": message, "mode": mode}
    response = requests.post(CHAT_URL, json=payload, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()