import re
import unicodedata

def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = "".join(c for c in text if c == "\n" or unicodedata.category(c)[0] != "C")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()

def split(text: str, limit: int) -> list[str]:
    """חלוקת טקסט למקטעים תוך שמירה ככל האפשר על גבולות משפטים."""
    chunks, cur = [], ""
    for sentence in re.split(r"(?<=[.!?:\n])\s+", text):
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if cur:
                chunks.append(cur); cur = ""
            chunks.append(sentence[:cut]); sentence = sentence[cut:].strip()
        if cur and len(cur) + len(sentence) + 1 > limit:
            chunks.append(cur); cur = ""
        cur = f"{cur} {sentence}".strip()
    return chunks + ([cur] if cur else [])
