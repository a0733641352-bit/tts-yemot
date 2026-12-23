import os
from dotenv import load_dotenv
load_dotenv()

VOICE_NAMES = ("Charon Puck Fenrir Orus Enceladus Iapetus Umbriel Algieba Algenib Rasalgethi Alnilam Schedar "
    "Achird Zubenelgenubi Sadachbia Sadaltager Zephyr Kore Leda Aoede Callirrhoe Autonoe Despina Erinome "
    "Laomedeia Achernar Gacrux Pulcherrima Vindemiatrix Sulafat").split()
MODELS = ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts")

def env(name, default=""):
    return os.getenv(name, default).strip()

GEMINI_API_KEY = env("GEMINI_API_KEY")
YEMOT_TOKEN = env("YEMOT_TOKEN")  # API key קבוע (מומלץ) או מספר:סיסמה
YEMOT_BASE = env("YEMOT_BASE", "https://www.call2all.co.il/ym/api")
APP_USER = env("APP_USER", "admin")
APP_PASSWORD = env("APP_PASSWORD")
DEFAULT_MODEL = env("DEFAULT_MODEL", MODELS[0])
VOICES = [v for v in env("ALLOWED_VOICES").split(",") if v in VOICE_NAMES] or VOICE_NAMES
DEFAULT_VOICE = env("DEFAULT_VOICE") if env("DEFAULT_VOICE") in VOICES else VOICES[0]
DEFAULT_FOLDER = env("DEFAULT_FOLDER", "ivr2:/1")
DATA_DIR = env("DATA_DIR", "data")
MAX_CHARS = int(env("MAX_CHARS", "6000"))
CHUNK_CHARS = int(env("CHUNK_CHARS", "1500"))
