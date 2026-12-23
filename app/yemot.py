import re
import threading

import httpx

from . import config
from .retry import retry

FOLDER_RE = re.compile(r"ivr2:/(\d{1,10}(/\d{1,10}){0,9})?")
NAME_RE = re.compile(r"[A-Za-z0-9_-]{1,40}\.wav")
_lock = threading.Lock()

class YemotError(RuntimeError):
    pass

def check_folder(folder: str) -> str:
    folder = folder.strip().rstrip("/")
    if folder == "ivr2:":
        folder = "ivr2:/"
    if not FOLDER_RE.fullmatch(folder):
        raise YemotError("× ×ª×× ×©×××× ×× ×ª×§××. ×××××: ivr2:/1/2")
    return folder

def _transient(e):
    if isinstance(e, httpx.HTTPStatusError):
        return e.response.status_code >= 500 or e.response.status_code == 429
    return isinstance(e, httpx.TransportError)

def _call(action, data, files=None):
    if not config.YEMOT_TOKEN:
        raise YemotError("××¡×¨ YEMOT_TOKEN")

    def send():
        # ××××§× × ×©×× ××××£ ×××§×©× ××× ×××ª×××ª, ××× ×©×× ×××¤××¢ ××××××
        r = httpx.post(f"{config.YEMOT_BASE}/{action}",
                       data={"token": config.YEMOT_TOKEN, **data}, files=files, timeout=90)
        r.raise_for_status()
        return r.json()

    try:
        res = retry(send, _transient)
    except (httpx.HTTPError, ValueError) as e:
        raise YemotError(f"×ª×§××ª ×ª×§×©××¨×ª ××× ××××ª ×××©×× ({type(e).__name__})") from None
    if res.get("responseStatus") != "OK":
        msg = str(res.get("message", res.get("responseStatus"))).replace(config.YEMOT_TOKEN, "***")
        if "MFA" in msg:
            msg += " â × ××¨×© ×××××ª ××-×©×××: ×¦×¨× API Key ×§×××¢ ××××××¨× ×××ª× ×-YEMOT_TOKEN"
        raise YemotError(f"××××ª ×××©××: {msg} (×××§× ×× ×××××ª IP ×××¨×©×××ª)")
    return res

def list_names(folder: str) -> set[str]:
    res = _call("GetIVR2Dir", {"path": check_folder(folder)})
    # ××××××ª ××× ×××©×××: ××× × ××ª×©××× (files[].name)
    if "files" not in res:
        raise YemotError("×ª×©×××ª GetIVR2Dir ××× ×¨×©×××ª ×§××¦××")
    return {f.get("name", "").lower() for f in res["files"]}

def next_name(names: set[str]) -> str:
    nums = [int(m[1]) for n in names if (m := re.match(r"(\d+)\.", n))]
    return f"{max(nums, default=-1) + 1:03d}.wav"

def upload(wav: bytes, folder: str, name: str = "", overwrite: bool = False) -> str:
    folder = check_folder(folder)
    if name and not NAME_RE.fullmatch(name):
        raise YemotError("×©× ×§×××¥ ×× ×ª×§××. ×××ª×××ª ××× ××××ª, ×¡×¤×¨××ª, _ ×× -, ××¡××××ª .wav")
    if overwrite and not name:
        raise YemotError("×××¨××¡× ×××× ××¦××× ×©× ×§×××¥")
    with _lock:
        if not overwrite:
            names = list_names(folder)
            name = name or next_name(names)
            if name.lower() in names:
                raise YemotError(f"××§×××¥ {name} ×××¨ ×§××× ××©××××")
        path = f"{folder.rstrip('/')}/{name}"
        # convertAudio=1: ××××ª ××××¨×× ××¤××¨×× ×××¤×× ×
        _call("UploadFile", {"path": path, "convertAudio": "1"},
              files={"file": (name, wav, "audio/wav")})
    return path
