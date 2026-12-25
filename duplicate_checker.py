import hashlib
import re
import unicodedata

def normalize(text):
    text = unicodedata.normalize("NFKC", str(text)).lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text

def fingerprint(question):
    parts = [
        question.get("subject", ""),
        question.get("difficulty", ""),
        question.get("question", ""),
        json_safe_options(question.get("options", [])),
    ]
    raw = " | ".join(normalize(x) for x in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def json_safe_options(value):
    if isinstance(value, (list, tuple)):
        return " ".join(map(str, value))
    return str(value or "")
