import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import config

ROOT = Path(config.DATA_DIR)

def path(job_id: str, ext: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", job_id):
        raise KeyError(job_id)
    return ROOT / f"{job_id}.{ext}"

def save(meta: dict):
    ROOT.mkdir(parents=True, exist_ok=True)
    path(meta["id"], "json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), "utf-8")

def load(job_id: str) -> dict:
    p = path(job_id, "json")
    if not p.exists():
        raise KeyError(job_id)
    return json.loads(p.read_text("utf-8"))

def create(wav: bytes, **fields) -> dict:
    meta = {"id": uuid.uuid4().hex, "created": datetime.now(timezone.utc).isoformat(),
            "status": "נוצר, ממתין להעלאה", "yemot_path": None, **fields}
    ROOT.mkdir(parents=True, exist_ok=True)
    path(meta["id"], "wav").write_bytes(wav)
    save(meta)
    return meta
