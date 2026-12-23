import logging
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from google.genai import errors
from pydantic import BaseModel, Field

from . import config, store, text, tts, yemot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("app")
security = HTTPBasic()

def auth(c: HTTPBasicCredentials = Depends(security)):
    if not config.APP_PASSWORD:
        raise HTTPException(503, "××© ××××××¨ APP_PASSWORD")
    user = secrets.compare_digest(c.username.encode(), config.APP_USER.encode())
    pw = secrets.compare_digest(c.password.encode(), config.APP_PASSWORD.encode())
    if not (user and pw):
        raise HTTPException(401, "×¤×¨×× ×× ××¡× ×©×××××", {"WWW-Authenticate": "Basic"})

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
private = [Depends(auth)]

class Generate(BaseModel):
    text: str = Field(min_length=1, max_length=config.MAX_CHARS)
    voice: str
    model: str
    style: str = Field("", max_length=200)

class Upload(BaseModel):
    folder: str = Field(max_length=120)
    filename: str = Field("", max_length=44)
    overwrite: bool = False

def job(job_id):
    try:
        return store.load(job_id)
    except KeyError:
        raise HTTPException(404, "×××¤×§× ×× × ××¦×× (×××ª×× ×©××©×¨×ª ×××¤×¢× ××××©)")

@app.get("/healthz")
def health():
    return {"ok": True}

@app.get("/", dependencies=private)
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")

@app.get("/api/options", dependencies=private)
def options():
    return {"voices": config.VOICES, "voice": config.DEFAULT_VOICE, "models": config.MODELS,
            "model": config.DEFAULT_MODEL, "folder": config.DEFAULT_FOLDER , "max": config.MAX_CHARS}

@app.post("/api/generate", dependencies=private)
def generate(req: Generate):
    script = text.clean(req.text)
    if req.voice not in config.VOICES or req.model not in config.MODELS or not script:
        raise HTTPException(422, "×§×× ×××× ×× ××§×¡× ×× ×ª×§×× ××")
    try:
        wav, chunks = tts.synthesize(script, req.voice, req.model, req.style.strip())
    except errors.APIError as e:
        log.error("Gemini error %s", e.code)
        msg = "××¨××× ××××¡×ª ××©××× ×××× ×××ª. × ×¡× ×©×× ×××××¨ ×××ª×¨" if e.code == 429 else f"×©××××ª Gemini ({e.code})"
        raise HTTPException(429 if e.code == 429 else 502, msg)
    except Exception as e:
        log.error("TTS failed: %s", type(e).__name__)
        raise HTTPException(502, str(e) if isinstance(e, RuntimeError) else "××¤×§×ª ××©××¢ × ××©××")
    return store.create(wav, voice=req.voice, model=req.model, style=req.style,
                        transcript="\n".join(chunks), chunks=len(chunks))

@app.get("/api/next-name", dependencies=private)
def suggest(folder: str):
    try:
        return {"filename": yemot.next_name(yemot.list_names(folder))}
    except yemot.YemotError as e:
        raise HTTPException(502, str(e))

@app.post("/api/jobs/{job_id}/upload", dependencies=private)
def upload(job_id: str, req: Upload):
    meta = job(job_id)
    try:
        saved = yemot.upload(store.path(job_id, "wav").read_bytes(), req.folder, req.filename.strip(), req.overwrite)
        meta.update(yemot_path=saved, status="× ×©××¨ ×××××ª ×××©××")
    except yemot.YemotError as e:
        meta["status"] = f"×××¢××× × ××©××: {e}"
        store.save(meta)
        raise HTTPException(502, str(e))
    store.save(meta)
    log.info("job %s uploaded to %s", job_id, saved)
    return meta

@app.get("/api/jobs/{job_id}/{kind}", dependencies=private)
def download(job_id: str, kind: str):
    meta = job(job_id)
    if kind == "txt":
        return PlainTextResponse(meta["transcript"], headers={"Content-Disposition": f'attachment; filename="{job_id}.txt"'})
    if kind in ("wav", "json"):
        return FileResponse(store.path(job_id, kind), filename=f"{job_id}.{kind}", media_type="audio/wav" if kind == "wav" else "application/json")
    raise HTTPException(404)
