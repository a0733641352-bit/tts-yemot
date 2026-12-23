import io
import wave

import httpx
from google import genai
from google.genai import errors

from . import config, text
from .retry import retry

def _transient(e):
    if isinstance(e, errors.APIError):
        return e.code in (429, 500, 502, 503, 504)
    return isinstance(e, httpx.TransportError)

def _one(client, chunk, voice, model, style):
    part = {"text": chunk}
    if style:
        part["speech_metadata"] = {"style": style}  # ×× ××××ª ×¡×× ××, ×× ×××§×¨××ª
    r = client.models.generate_content(
        model=model,
        contents=[{"role": "user", "parts": [part]}],
        config={"response_modalities": ["AUDIO"], "speech_config": {"voice_config": {"voice": voice}}},
    )
    try:
        data = r.candidates[0].content.parts[0].inline_data.data
    except (AttributeError, IndexError, TypeError):
        data = None
    if not data:
        raise RuntimeError("Gemini ×× ×××××¨ ×©××¢")
    return data

def _frames(data):
    if data[:4] != b"RIFF":  # PCM ×××××: 24kHz, ××× ×, 16 ×××
        return (1, 2, 24000), data
    with wave.open(io.BytesIO(data)) as w:
        return (w.getnchannels(), w.getsampwidth(), w.getframerate()), w.readframes(w.getnframes())

def synthesize(script: str, voice: str, model: str, style: str = ""):
    """×××××¨ (wav_bytes, chunks)."""
    if not config.GEMINI_API_KEY:
        raise RuntimeError("××¡×¨ GEMINI_API_KEY")
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    chunks = text.split(script, config.CHUNK_CHARS)
    params, frames = None, []
    for chunk in chunks:
        p, f = _frames(retry(lambda: _one(client, chunk, voice, model, style), _transient, base=5))
        if params and p != params:
            raise RuntimeError("×¤××¨×× ×©××¢ ×× ×××× ××× ××××§××")
        params = p
        frames.append(f)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(params[0]); w.setsampwidth(params[1]); w.setframerate(params[2])
        w.writeframes(b"".join(frames))
    return out.getvalue(), chunks
