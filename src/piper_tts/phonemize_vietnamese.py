"""Vietnamese syllable tokenizer for voices using onset, rhyme and tone IDs."""

import json
import logging
import os
import re
from functools import lru_cache
import unicodedata as ud
from pathlib import Path
from types import MappingProxyType
from typing import Container, Iterable, Iterator, Optional, Union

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


def _lexicon(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not all(
        isinstance(v, str) and re.fullmatch(r"\w+", ud.normalize("NFC", k)) and v.strip() for k, v in data.items()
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
                raise ValueError(f"Unsupported letter U+{ord(char):04X}. Add a lexicon entry.")
        else:
            raise ValueError(f"Unsupported character U+{ord(char):04X}")
    return parts


# Include combining marks so decomposed Vietnamese works without normalizing
# an entire book. Underscores are separators except in explicit overrides.
_PARTS = re.compile(r"[\w\u0300-\u036f]+|\s+|[^\w\s]")
_PUNCTUATION = ".,!?;:()-'"


class VietnamesePhonemizer:
    """One validated snapshot per voice. Inputs are complete phrases or lines."""

    def __init__(self, symbols: Iterable[str],
                 lexicon: Optional[Union[str, Path]] = None,
                 strict: Optional[bool] = None):
        path = os.getenv("PIPER_VI_LEXICON") if lexicon is None else lexicon
        self.strict = os.getenv("PIPER_VI_STRICT") == "1" if strict is None else strict
        self.symbols = frozenset(symbols)
        names = _lexicon(path) if path else {}
        for key, words in names.items():
            try:
                for word in words:
                    _syllable(word, self.symbols)
            except ValueError as exc:
                raise ValueError(f"Invalid lexicon entry {key!r}: {exc}") from exc
        self.names = MappingProxyType({k: tuple(v) for k, v in names.items()})
        # A per-instance bounded cache, without a reference back to the voice.
        inventory = self.symbols

        @lru_cache(maxsize=4096)
        def encode(word):
            try:
                return tuple(_syllable(word, inventory))
            except ValueError:
                return ()

        self._encode = encode

    def _word(self, token: str):
        word = token.lower()
        if token in self.names:
            words = self.names[token]
        elif self.strict:
            yield _syllable(word, self.symbols)
            return
        elif token in _ACRONYMS:
            words = _ACRONYMS[token].split()
        elif word in _NAMES:
            words = _NAMES[word].split()
        elif encoded := self._encode(word):
            yield encoded
            return
        else:
            words = []
            if word.isascii() and word.isalpha() and not (token.isupper() and len(token) <= 4):
                words = _approximate(word, self.symbols)
            if not words:
                if not word.isdecimal():
                    _LOG.warning("Spelling unrecognized token %r", token)
                words = _spell(word)
        for part in words:
            yield self._encode(part) or _syllable(part, self.symbols)

    def iter_sentences(self, text: str) -> Iterator[list[str]]:
        """Keep only the current sentence. Limit repeated punctuation and words."""
        tokens: list[str] = []
        count = 0
        have_speech = False
        for match in _PARTS.finditer(text):
            raw = match[0]
            if raw.isspace():
                if "\n" in raw and tokens:
                    yield tokens
                    tokens, count = [], 0
                continue
            if len(raw) > 1024:
                raise ValueError(f"Word too long at character {match.start()}")
            part = ud.normalize("NFC", raw).translate(_PUNCT)
            if not part:
                continue
            if part == "...":
                part = "."
            if part in _PUNCTUATION:
                if tokens:
                    if tokens[-1] in _PUNCTUATION:
                        if part in ".!?":
                            tokens[-1] = part
                    else:
                        tokens.append(part)
                    if part in ".!?" or (part in ",;:" and count >= 30):
                        yield tokens
                        tokens, count = [], 0
                continue
            if part not in self.names and not any(c.isalnum() for c in part):
                if part != "_":
                    if self.strict:
                        raise ValueError(f"Unsupported symbol {part!r}")
                    _LOG.warning("Skipping symbol %r", part)
                continue
            for token in ([part] if part in self.names else part.split("_")):
                if not token:
                    continue
                for encoded in self._word(token):
                    if count >= 50:
                        yield tokens
                        tokens, count = [], 0
                    if tokens:
                        tokens.append(" ")
                    tokens.extend(encoded)
                    count += 1
                    have_speech = True
        if tokens:
            yield tokens
        if not have_speech and text.strip():
            raise ValueError("Vietnamese input contains no speakable words")

    def phonemize(self, text: str) -> list[list[str]]:
        return list(self.iter_sentences(text))


def phonemize_vietnamese(text: str, symbols: Iterable[str]) -> list[list[str]]:
    """List-returning API for callers without a persistent PiperVoice."""
    return VietnamesePhonemizer(symbols).phonemize(text)
