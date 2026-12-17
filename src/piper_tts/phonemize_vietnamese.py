"""Vietnamese syllable tokenizer for voices using onset, rhyme and tone IDs."""

import re
import unicodedata as ud
from typing import Container

_TONES = {"\u0301": "sac", "\u0300": "huyen", "\u0309": "hoi",
          "\u0303": "nga", "\u0323": "nang"}
_ONSETS = set("b c d đ g h k l m n p q r s t v x ch gh gi kh nh ng ngh ph qu th tr".split())
_PUNCT = str.maketrans({"…": "...", "—": ",", "–": ",", "“": "", "”": "",
                        "‘": "", "’": "", '"': "", "\ufeff": ""})


def _syllable(word: str, symbols: Container[str]) -> list[str]:
    # Retain breve, circumflex and horn even when the dot below sorts first.
    chars = ud.normalize("NFD", word)
    tones = [_TONES[c] for c in chars if c in _TONES]
    bare = ud.normalize("NFC", "".join(c for c in chars if c not in _TONES))
    if word.isalpha() and len(tones) <= 1:
        for n in (3, 2, 1, 0):
            onset, rhyme = bare[:n], bare[n:]
            if n and (onset not in _ONSETS or onset not in symbols):
                continue
            if rhyme in symbols and rhyme[0] in "aăâeêioôơuưy":
                return ([onset] if onset else []) + [rhyme, tones[0] if tones else "ngang"]
    raise ValueError(f"Unsupported Vietnamese syllable {word!r}. Spell out numbers and foreign words.")


def phonemize_vietnamese(text: str, symbols: Container[str]) -> list[list[str]]:
    """Bound individual ONNX calls even for text lacking terminal punctuation."""
    text = ud.normalize("NFC", text.lower()).translate(_PUNCT)
    sentences: list[list[str]] = []
    tokens: list[str] = []
    count = 0
    space = False
    for part in re.findall(r"\w+|\s+|[^\w\s]", text):
        if part.isspace():
            space = True
            if "\n" in part and tokens:
                sentences.append(tokens)
                tokens, count = [], 0
            continue
        if part in ".,!?;:()-'":
            if tokens:
                tokens.append(part)
            if tokens and (part in ".!?" or (part in ",;:" and count >= 30)):
                sentences.append(tokens)
                tokens, count = [], 0
            space = True
            continue
        if count >= 50:
            sentences.append(tokens)
            tokens, count = [], 0
        if tokens and space:
            tokens.append(" ")
        tokens.extend(_syllable(part, symbols))
        count += 1
        space = False
    if tokens:
        sentences.append(tokens)
    return sentences
