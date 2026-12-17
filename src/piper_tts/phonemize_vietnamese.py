"""Vietnamese syllable tokenizer for voices using onset, rhyme and tone IDs."""

import json
import logging
import os
import re
from functools import lru_cache
import unicodedata as ud
from typing import Container

_LOG = logging.getLogger(__name__)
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


# All expansions return *Vietnamese* text. Never change the speaker or ID map.
_NAMES = {
    "camera": "ca mê ra", "video": "vi đi ô", "micro": "mi cờ rô",
    "vali": "va li", "alo": "a lô", "nilon": "ni lông", "inox": "i nốc",
    "apple": "áp pồ", "iphone": "ai phôn", "macbook": "mác búc", "pro": "pờ rô",
    "facebook": "phây búc", "google": "gu gồ", "github": "ghít hắp",
    "laptop": "láp tóp", "microsoft": "mai cờ rô sốp", "youtube": "du túp",
    "email": "i meo", "bluetooth": "bờ lu tút", "web": "u ép", "game": "ghêm",
    "wifi": "quai phai", "internet": "in tơ nét", "software": "sóp que",
    "london": "luân đôn", "paris": "pa ri", "new": "niu", "york": "oóc",
    "louis": "lu i", "john": "giôn", "michael": "mai cồ", "james": "giêm",
    "harry": "ha ri", "potter": "pót tơ", "alice": "a lít", "sarah": "se ra",
    "sherlock": "sơ lốc", "holmes": "hôm", "smith": "sờ mít",
    "formalin": "pho ma lin", "bros": "bờ rô", "cccd": "xê xê xê đê",
    "chatgpt": "chát gi pi ti", "openai": "âu pần ây ai", "wi": "quai", "fi": "phai",
    "william": "uy li am", "robert": "rô bớt", "thomas": "tô mát",
    "christopher": "cờ rít tơ phơ", "washington": "oa sinh tơn", "boston": "bót tơn",
    "smartphone": "sờ mát phôn", "netflix": "nét phờ lích", "python": "pai thờn",
    "browser": "bờ rao dơ", "android": "an đờ roi", "chicago": "si ca gô",
    "blue": "bờ lu", "cartoon": "ca tun", "backup": "bách ắp",
    "coffee": "cà phê", "hotel": "hô ten", "david": "đây vít",
}
_ACRONYMS = {"AI": "ây ai", "CEO": "xi i ô", "IT": "ai ti", "CCCD": "xê xê xê đê",
             "USB": "diu ét bi", "API": "ây pi ai", "GPS": "gi pi ét"}
_LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    "ây", "bi", "xi", "đi", "i", "ép", "gi", "ết", "ai", "giây", "cây", "eo",
    "em", "en", "ô", "pi", "kiu", "a", "ét", "ti", "diu", "vi", "đắp bờ liu",
    "ích", "quai", "dét")))
_DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()
_VOWEL = dict(zip("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split(),
                  "a e ơ o ao ai e ơ ây i i ô oi u u".split()))
_INITIAL = dict(zip("B CH D DH F G HH JH K L M N NG P R S SH T TH V W Y Z ZH".split(),
                    "b ch đ đ ph g h gi c l m n ng p r x s t th v qu d d gi".split()))
_FINAL = {"M": "m", "N": "n", "NG": "ng", "K": "c", "G": "c", "D": "t",
          "T": "t", "P": "p", "B": "p", "S": "t", "Z": "t", "CH": "ch"}


@lru_cache(maxsize=1)
def _english():
    try:
        import cmudict
    except ImportError:
        _LOG.warning("Install cmudict for English word lookup. Using spelling instead.")
        return {}
    return cmudict.dict()


def _approximate(word, symbols):
    """Approximate a CMU pronunciation using legal onset/rhyme combinations."""
    variants = _english().get(word)
    if not variants:
        return []
    phones = [ph.rstrip("012") for ph in variants[0]]
    vowels = [i for i, ph in enumerate(phones) if ph in _VOWEL]
    result = []
    for j, i in enumerate(vowels):
        end = vowels[j + 1] - 1 if j + 1 < len(vowels) else len(phones)
        start = _INITIAL.get(phones[i - 1], "") if i else ""
        vowel = _VOWEL[phones[i]]
        if start == "qu" and vowel == "u":
            start = "v"
        if vowel[0] in "ei":
            start = {"c": "k", "g": "gh", "ng": "ngh"}.get(start, start)
        final = _FINAL.get(phones[i + 1], "") if i + 1 < end else ""
        if vowel + final not in symbols:
            final = ""
        if final in ("p", "t", "c", "ch"):
            vowel = ud.normalize("NFC", vowel + "\u0301")
        result.append(start + vowel + final)
    return result


@lru_cache(maxsize=8)
def _lexicon(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not all(
        isinstance(v, str) and k.strip() and v.strip() for k, v in data.items()
    ):
        raise ValueError("Expected a JSON object mapping names to Vietnamese readings")
    return {ud.normalize("NFC", k): ud.normalize("NFC", v.lower()).split()
            for k, v in data.items()}


def _spell(word):
    parts = []
    for char in word:
        if char.isdecimal():
            parts.append(_DIGITS[int(char)])
        elif char.isalpha():
            base = ud.normalize("NFD", char.replace("đ", "d"))[0]
            if base in _LETTERS:
                parts.extend(_LETTERS[base].split())
            else:
                _LOG.warning("Skipping unsupported character U+%04X", ord(char))
    return parts


def _reading(token, symbols, names, strict):
    word = token.lower()
    if token in names:
        return names[token]
    if strict:
        _syllable(word, symbols)
        return [word]
    if token in _ACRONYMS:
        return _ACRONYMS[token].split()
    if word in _NAMES:
        return _NAMES[word].split()
    try:
        _syllable(word, symbols)
        return [word]
    except ValueError:
        pass
    if word.isascii() and word.isalpha() and not (token.isupper() and len(token) <= 4):
        approx = _approximate(word, symbols)
        if approx:
            return approx
    if not word.isdecimal():
        _LOG.warning("Spelling unrecognized token %r", token)
    return _spell(word)


def _expand(text, symbols):
    strict = os.getenv("PIPER_VI_STRICT") == "1"
    path = os.getenv("PIPER_VI_LEXICON")
    names = _lexicon(path) if path else {}
    for part in re.findall(r"\w+|\s+|[^\w\s]", text):
        if part.isspace() or part in ".,!?;:()-'":
            yield part
        elif part.isalnum() or part in names or strict:
            words = _reading(part, symbols, names, strict)
            for i, word in enumerate(words):
                if i:
                    yield " "
                yield word
        else:
            if part != "_":
                _LOG.warning("Skipping symbol %r", part)
            yield " "


def phonemize_vietnamese(text: str, symbols: Container[str]) -> list[list[str]]:
    """Bound individual ONNX calls even for text lacking terminal punctuation."""
    text = ud.normalize("NFC", text).translate(_PUNCT)
    sentences: list[list[str]] = []
    tokens: list[str] = []
    count = 0
    space = False
    for part in _expand(text, symbols):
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
