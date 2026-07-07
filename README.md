# SunaSunau 

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Modal](https://img.shields.io/badge/Deployed%20on-Modal-black.svg)](https://modal.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-red.svg)](https://streamlit.io)
[![Live Demo](https://img.shields.io/badge/Demo-Live-brightgreen.svg)](https://sunasunau.streamlit.app/)

> A Nepali voice assistant featuring speech recognition, punctuation restoration, 
> and a fine-tuned Nepali chat model. The Streamlit UI captures audio, calls 
> Modal-hosted inference endpoints, and plays back TTS output.

**Live Demo:** [sunasunau.streamlit.app](https://sunasunau.streamlit.app/)  
**Blog:** [Building SunaSunau: A Nepali Voice Assistant with ASR, Punctuation Restoration, and LLM Fine-Tuning](https://sunasunau.hashnode.dev/building-sunasunau-a-nepali-voice-assistant-with-asr-punctuation-restoration-and-llm-fine-tuning)

## Demo

![SunaSunau — Audio capture and transcription](ss/demo_speak.png)
*Audio recording and transcription interface — captured Nepali speech ready for processing.*

![SunaSunau — Chat response in Nepali](ss/demo_chat.png)
*Chat interface showing a Nepali query and response in factual mode.*

---

## Prerequisites

- **Python 3.10+**
- **FFmpeg** installed on your system (required for audio processing)
- **Modal CLI** installed and configured (`pip install modal` then `modal setup`)

## Quickstart

1. Clone this repository and create a virtual environment.
2. Install dependencies:
```bash
   pip install -r requirements.txt
```
3. Run the Streamlit app locally:
```bash
   streamlit run app.py
```

---

## Project Structure

```text
SunaSunau/
├── app.py              # Main Streamlit application UI
├── modal_app.py        # Modal API backend (ASR, Punctuation, LLM inference)
├── services/           # Helper services
│   ├── modal_api.py    # Functions to interact with Modal endpoints
│   └── tts.py          # Edge TTS integration
├── .streamlit/         # Streamlit configuration and secrets
├── requirements.txt    # Python dependencies for the Streamlit app
└── demo.wav            # Sample audio file for testing
```

---

## Architecture at a Glance

- **Streamlit UI**: handles audio input, text editing, and response playback
- **Modal API**: hosts the ASR + punctuation pipeline and the chat model
- **Models on volumes**: ASR + punctuation stored on Modal Volume, LoRA adapter 
  and Llama base cached in separate volumes

```mermaid
flowchart LR
    A[User voice] --> B[Streamlit UI]
    B -->|POST /transcribe| C[Modal ASR + Punc]
    C -->|text| B
    B -->|POST /chat| D[Modal Llama 3.1 8B + LoRA]
    D -->|reply| B
    B --> E[Edge TTS]
    E --> F[Audio playback]
```

---

## ML Models

### ASR (Speech to Text)

- **Model**: Wav2Vec2 (`facebook/wav2vec2-xls-r-300m`, fine-tuned with CTC)
- **Location**: Modal volume mounted at `/models`, loaded from `/models/models/asr`
- **Runtime**: CPU in Modal
- **Output**: raw Nepali transcript (no punctuation)
- **Results**: WER 0.6058 | CER 0.1503

### Punctuation Restoration

- **Model**: XLM-RoBERTa (`xlm-roberta-base`, token classification) with labels 
  `O`, `PERIOD`, `COMMA`, `QUESTION`
- **Location**: Modal volume mounted at `/models`, loaded from `/models/models/punc`
- **Runtime**: CPU in Modal
- **Output**: transcript with restored punctuation marks
- **Results**: PERIOD F1 0.97 | COMMA F1 0.79 | QUESTION F1 0.85 | Macro F1 0.87

### Nepali Chat Model

- **Base model**: Llama 3.1 8B Instruct (`meta-llama/Llama-3.1-8B-Instruct`)
- **Fine-tuning**: QLoRA (4-bit NF4 quantization + LoRA adapters, Rank 16, Alpha 32)
- **Adapter**: stored on a dedicated Modal volume mounted at `/adapter`
- **Runtime**: GPU (T4) in Modal
- **Modes**: `factual` (temperature 0.3) and `emotional` (temperature 0.35)

---

## Inference Pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant S as Streamlit
    participant A as Modal ASR+Punc
    participant C as Modal Chat
    participant T as Edge TTS

    U->>S: Record or upload audio
    S->>A: POST /transcribe (audio/wav)
    A-->>S: { text, asr_text }
    U->>S: Edit or confirm text
    S->>C: POST /chat { message, mode }
    C-->>S: { text, mode }
    S->>T: Synthesize speech
    T-->>S: MP3 bytes
    S-->>U: Autoplay response
```

---

## Modal Hosting Details

Modal app definition is in [modal_app.py](modal_app.py). It exposes a FastAPI app 
with two endpoints:

- `POST /transcribe`
  - Input: multipart file named `file` (wav/mp3 supported; converted to 16 kHz mono)
  - Output: JSON with `asr_text` and punctuated `text`
- `POST /chat`
  - Input: JSON `{ "message": "...", "mode": "factual" | "emotional" }`
  - Output: JSON `{ "text": "...", "mode": "..." }`

Modal configuration highlights:

- **Volumes**: `nepali-models` (ASR + Punc), `nepali-adapter` (LoRA), 
  `llama3-1-8b-cache` (base model cache)
- **Secrets**: `hf-token` for Hugging Face downloads (used during image build 
  or cache warmup)
- **Image**: Debian slim + ffmpeg + pinned Transformers stack

---

## Streamlit Interface

The Streamlit UI lives in [app.py](app.py) and provides:

- Audio recorder and a demo audio shortcut
- Transcription button that calls `POST /transcribe`
- Chat section with mode toggle (`factual` / `emotional`)
- Reply card and TTS playback using Edge TTS

### Config and Secrets

The app uses Streamlit secrets to point to Modal endpoints:

```
MODAL_TRANSCRIBE_URL = "https://<your-modal-app>.modal.run/transcribe"
MODAL_CHAT_URL = "https://<your-modal-app>.modal.run/chat"
```

These are read in [services/modal_api.py](services/modal_api.py).

---

## Deployment Notes

### Modal (API Backend)

1. Upload model folders to the Modal volumes:
   - `models/asr` → `nepali-models` volume
   - `models/punc` → `nepali-models` volume
   - LoRA adapter files → `nepali-adapter` volume
2. Ensure Llama base model cache is available in `llama3-1-8b-cache`
3. Deploy the Modal app:
```bash
   modal deploy modal_app.py
```
4. Copy the deployed endpoint URLs into Streamlit secrets

### Streamlit

- Local: `streamlit run app.py`
- Hosted: set the same secrets in your Streamlit deployment dashboard

---

## Limitations & Known Issues

- **Cold Starts:** Modal T4 GPU containers may experience a cold start delay 
  on the first request after inactivity.
- **ASR Noise Sensitivity:** Transcription quality degrades in noisy environments. 
  This stems primarily from the limited diversity of available Nepali ASR training 
  data rather than a fundamental architectural constraint — the model was fine-tuned 
  on clean recordings and has not been exposed to noise-augmented samples.
- **Chat Quality:** The Llama 3.1 8B base model has limited Nepali pretraining, 
  and the QLoRA adapter is constrained by the scarcity of high-quality Nepali 
  instruction-tuning data. Responses can be incoherent or factually unreliable 
  outside narrow general knowledge prompts — a known open problem in low-resource 
  language LLM development.
- **UI:** The interface is functional but not production-polished; the focus of 
  this project was the ML pipeline rather than frontend refinement.
- **Scope:** This is a proof-of-concept for an end-to-end Nepali voice pipeline, 
  not a production assistant. All three models are optimized exclusively for Nepali.

---

## Future Enhancements

- **Noise-robust ASR:** Fine-tune on noise-augmented Nepali audio (room reverb, 
  background noise overlays) or migrate to a Whisper-based architecture for 
  improved robustness.
- **LM-assisted decoding:** Integrate a language model during ASR decoding to 
  reduce word-level errors stemming from Devanagari spelling variation.
- **Better LLM backbone:** Evaluate models with stronger multilingual pretraining 
  (Gemma 2, Qwen 2.5) as the QLoRA base, where Nepali representations are less 
  sparse.
- **Larger instruction dataset:** Curate or synthetically generate a higher-quality 
  Nepali instruction-tuning dataset to improve chat coherence and factual grounding.
- **RAG for factual queries:** Implement Retrieval-Augmented Generation to ground 
  factual responses in a verified Nepali knowledge base.
- **Streaming responses:** Implement token streaming from the Modal chat endpoint 
  to reduce perceived latency on the Streamlit UI.
- **UI polish:** Redesign the Streamlit interface with a cleaner layout, loading 
  states, and better error handling for failed transcriptions or chat timeouts.
- **Multi-turn conversation:** Extend the chat endpoint to maintain conversation 
  history across turns rather than treating each message independently.