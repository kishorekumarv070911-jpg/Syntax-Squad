
import unicodedata


def normalize_text(text: str) -> str:

    text = unicodedata.normalize("NFC", text)

    text = text.casefold()

    text = " ".join(text.split())

    return text
