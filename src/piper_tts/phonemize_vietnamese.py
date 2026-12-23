"""Vietnamese syllable tokenizer for voices using onset, rhyme and tone IDs."""

import json
import logging
import os
import re
import unicodedata as ud
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import Container, Iterable, Iterator, Optional, Sequence, Union

from .vietnamese_stem import normalize_stem

_LOG = logging.getLogger(__name__)
_TONES = {"\u0301": "sac", "\u0300": "huyen", "\u0309": "hoi",
          "\u0303": "nga", "\u0323": "nang"}
_ONSETS = set("b c d đ g h k l m n p r s t v x ch gh gi kh nh ng ngh ph qu th tr".split())
_CHECKED = ("p", "t", "c", "ch")
_VOWELS = "aăâeêioôơuưy"
# Only ',' and '.' are trained punctuation in the voice; map others cleanly.
_PUNCT = str.maketrans({
    "…": ".", "—": ",", "–": ",", ";": ",", ":": ",", "!": ".", "?": ".",
    "“": "", "”": "", "‘": "", "’": "", '"': "", "'": "",
    "«": "", "»": "", "(": "", ")": "", "[": "", "]": "", "\ufeff": "",
})
_BREAK_BEFORE = frozenset(
    "nhưng mà nên vì bởi tuy nếu rồi hoặc để rằng còn và".split()
)


def _encode_bare(bare: str, tone: str, symbols: Container[str]) -> Optional[list[str]]:
    def _ok(r: str) -> bool:
        return bool(r) and r in symbols and r[0] in _VOWELS and not (
            r.endswith(_CHECKED) and tone not in ("sac", "nang")
        )

    if bare == "gi" and "gi" in symbols and _ok("i"):
        return ["gi", "i", tone]
    if bare.startswith("gi") and len(bare) > 2 and "gi" in symbols and bare[2] not in "aăâeoôơuưy" and _ok("i" + bare[2:]):
        return ["gi", "i" + bare[2:], tone]
    if bare.startswith("quy") and len(bare) > 3 and "qu" in symbols and not _ok(bare[2:]) and _ok("i" + bare[3:]):
        return ["qu", "i" + bare[3:], tone]
    for n in (3, 2, 1, 0):
        onset, rhyme = bare[:n], bare[n:]
        if n and (onset not in _ONSETS or onset not in symbols):
            continue
        if onset == "c" and rhyme and rhyme[0] in "eêi":
            continue
        if onset == "ng" and rhyme and rhyme[0] in "eêi":
            continue
        if onset in ("gh", "ngh") and rhyme and rhyme[0] not in "eêi":
            continue
        if onset == "k" and rhyme and rhyme[0] not in "eêiy":
            continue
        if _ok(rhyme):
            return ([onset] if onset else []) + [rhyme, tone]
    return None


def _syllable(word: str, symbols: Container[str]) -> list[str]:
    # Retain breve, circumflex and horn even when the dot below sorts first.
    chars = ud.normalize("NFD", word)
    tones = [_TONES[c] for c in chars if c in _TONES]
    bare = ud.normalize("NFC", "".join(c for c in chars if c not in _TONES))
    if word.isalpha() and len(tones) <= 1:
        if encoded := _encode_bare(bare, tones[0] if tones else "ngang", symbols):
            return encoded
    raise ValueError(f"Unsupported Vietnamese syllable {word!r}. Spell out numbers and foreign words.")


def _repair_vi(word: str, symbols: Container[str]) -> Optional[list[str]]:
    """Best-effort repair for common Vietnamese typing/OCR glitches in non-strict mode."""
    chars = ud.normalize("NFD", word)
    tones = [_TONES[c] for c in chars if c in _TONES]
    bare = ud.normalize("NFC", "".join(c for c in chars if c not in _TONES))
    if not bare or not bare.isalpha():
        return None
    fixed_bare = bare.replace("ưo", "ươ")
    if fixed_bare == bare and "uơ" in bare:
        fixed_bare = bare.replace("uơ", "ươ")
    if len(tones) <= 1 and fixed_bare == bare:
        return None
    return _encode_bare(fixed_bare, tones[0] if tones else "ngang", symbols)


# All expansions return *Vietnamese* text. Never change the speaker or ID map.
# Keep only common loanwords whose Vietnamese reading differs from CMUdict.
_NAMES = {
    "camera": "ca mê ra", "micro": "mi cờ rô",
    "vali": "va li", "alo": "a lô", "nilon": "ni lông", "inox": "i nốc",
    "coffee": "cà phê", "email": "i meo", "web": "u ép", "game": "ghêm",
    "youtube": "du túp",
}
# Only acronyms that collide with Vietnamese words or use Vietnamese letter names.
_ACRONYMS = {"AI": "ây ai", "CCCD": "xê xê xê đê"}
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
_CLUSTER = {"S": "sờ", "P": "pờ", "B": "bờ", "K": "cờ", "F": "phờ", "G": "gờ"}
_ROMAN_VAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
_SCALES = ("", "nghìn", "triệu", "tỷ")
_RE_THOUS_DOT = re.compile(r"\d{1,3}(?:\.\d{3})+")
_RE_THOUS_COMMA = re.compile(r"\d{1,3}(?:,\d{3}){2,}")
_RE_INVISIBLE = re.compile(r"[\u00ad\u200b-\u200d\u2060\ufeff]")
_RE_ELLIPSIS_MID = re.compile(r"(?:\.\.\.|…)(?=\s+[a-zà-ỹđ])")
_RE_ROMAN = re.compile(
    r"(?i)\b((?:vua|hoàng\s+đế|nữ\s+hoàng|giáo\s+hoàng)\s+[A-ZÀ-ỸĐ][\wÀ-ỹđ-]+|chương|phần|tập|hồi|mục|quyển|thế\s+kỷ|thế\s+chiến|quận|cấp|loại|hạng|giai\s+đoạn|thời\s+kỳ|đợt|bước|bài|điều|khoản|khổ|cảnh|màn|đại\s+hội|hội\s+nghị|nghị\s+quyết|khóa|vua|hoàng\s+đế|giáo\s+hoàng|lần\s+thứ)(\s+)"
    r"(?-i:(C|XC|XL|L?X{0,3}(?:IX|IV|V?I{0,3})))\b"
)
_RE_PHONE_DOT = re.compile(r"(?<![\d.])(0[1-9]\d{1,2}(?:\.\d{3,4}){1,2})(?!\d)")
_RE_DATE_FULL = re.compile(r"\b(0?[1-9]|[12]\d|3[01])[/\-](0?[1-9]|1[0-2])[/\-]([12]\d{3})\b")
_RE_DATE_ISO = re.compile(r"\b([12]\d{3})-(0?[1-9]|1[0-2])-(0?[1-9]|[12]\d|3[01])\b")
_RE_DATE_SHORT1 = re.compile(
    r"(?i)(\b(?:ngày|dịp|lễ|mùng|hôm|đêm|sáng|chiều|tối)\s+)(0?[1-9]|[12]\d|3[01])/(0?[1-9]|1[0-2])\b"
)
_RE_DATE_SHORT2 = re.compile(
    r"(?i)(tháng\s+\S+(?:\s+\S+)?\s+(?:và|đến|tới|hay|hoặc)\s+)(0?[1-9]|[12]\d|3[01])/(0?[1-9]|1[0-2])\b"
)
_RE_TIME_HM = re.compile(r"\b([01]?\d|2[0-3])\s*[hH]\s*([0-5]\d)\b")
_RE_TIME_H = re.compile(r"\b([01]?\d|2[0-3])\s*[hH](?![\w\u0300-\u036f])")
_RE_TIME_COLON = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?\b")
_RNUM = r"-?(?:\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)"
_RE_RANGE = re.compile(
    rf"(?<![\w.,])({_RNUM})(%?)\s*[-–—]\s*({_RNUM})(%?)(?![\w]|(?:\.\d)|(?:,\d))"
)
_RE_PCT = re.compile(r"(?<![\w.,-])(-?\d+(?:[.,]\d+)?)\s*%")
_RE_THOUS_DEC_VI = re.compile(r"(?<![\w.,-])(-?\d{1,3}(?:\.\d{3})+),(\d+)(?![\w])")
_RE_THOUS_DEC_EN = re.compile(r"(?<![\w.,-])(-?\d{1,3}(?:,\d{3})+)\.(\d+)(?![\w])")
_RE_THOUS = re.compile(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d{1,3}(?:,\d{3}){2,})(?![\w])")
_RE_DEC = re.compile(r"(?<![\w.,-])(-?\d+[.,]\d+)(?![\w])")
_RE_NEG = re.compile(r"(?<![\w.,-])(-\d{1,32})(?![\w])")
_RE_INT = re.compile(r"\b(\d{1,32})\b")
_RE_HYPHEN = re.compile(r"(?<=\w)-(?=\w)")
_RE_ASCII_DIGIT = re.compile(r"\d")
_RE_ROMAN_CHAR = re.compile(r"[IVXLC]")
_RE_DEC_SPLIT = re.compile(r"[.,]")
_RE_LEXICON_KEY = re.compile(r"\w+")
_RE_LEX_HOLD = re.compile(r"\ue000([\ue010-\ue029]+)\ue001")


def _pua_encode(index: int) -> str:
    chars = []
    while True:
        index, rem = divmod(index, 26)
        chars.append(chr(0xE010 + rem))
        if not index:
            return "\ue000" + "".join(reversed(chars)) + "\ue001"


def _pua_decode(code: str) -> int:
    val = 0
    for ch in code:
        val = val * 26 + (ord(ch) - 0xE010)
    return val


def _roman_to_int(s: str) -> int:
    total = prev = 0
    for ch in reversed(s):
        val = _ROMAN_VAL[ch]
        total += -val if val < prev else val
        prev = val
    return total


def _vi_month(m: int) -> str:
    return "tư" if m == 4 else _vi_int(str(m))


def _vi_triple(n: int, full: bool) -> list[str]:
    h, rem = divmod(n, 100)
    t, u = divmod(rem, 10)
    out: list[str] = []
    if h or full:
        out.extend([_DIGITS[h], "trăm"])
    if t > 1:
        out.extend([_DIGITS[t], "mươi"])
        if u == 1:
            out.append("mốt")
        elif u == 5:
            out.append("lăm")
        elif u:
            out.append(_DIGITS[u])
    elif t == 1:
        out.append("mười")
        if u == 5:
            out.append("lăm")
        elif u:
            out.append(_DIGITS[u])
    elif u:
        if h or full:
            out.append("linh")
        out.append(_DIGITS[u])
    return out


def _vi_int(raw: str) -> str:
    if len(raw) > 12 or (len(raw) > 1 and raw[0] == "0"):
        return " ".join(_DIGITS[int(c)] for c in raw)
    n = int(raw)
    if n == 0:
        return "không"
    groups = []
    while n:
        n, g = divmod(n, 1000)
        groups.append(g)
    out: list[str] = []
    for idx in range(len(groups) - 1, -1, -1):
        g = groups[idx]
        if not g:
            continue
        out.extend(_vi_triple(g, bool(out)))
        if _SCALES[idx]:
            out.append(_SCALES[idx])
    return " ".join(out)


def _vi_frac(frac: str) -> str:
    if len(frac) <= 2 and frac[0] != "0":
        return _vi_int(frac)
    return " ".join(_DIGITS[int(c)] for c in frac)


def _vi_num(raw: str) -> str:
    neg = raw.startswith("-")
    s = raw[1:] if neg else raw
    prefix = "âm " if neg else ""
    if _RE_THOUS_DOT.fullmatch(s):
        return prefix + _vi_int(s.replace(".", ""))
    if _RE_THOUS_COMMA.fullmatch(s):
        return prefix + _vi_int(s.replace(",", ""))
    if "," in s or "." in s:
        whole, frac = _RE_DEC_SPLIT.split(s, maxsplit=1)
        return f"{prefix}{_vi_int(whole)} phẩy {_vi_frac(frac)}"
    return prefix + _vi_int(s)


def _date_short(m: re.Match[str]) -> str:
    return f"{m[1]}{_vi_int(str(int(m[2])))} tháng {_vi_month(int(m[3]))}"


def _normalize_vi(text: str) -> str:
    """Normalize basic Vietnamese numbers, dates, times and punctuation."""
    if not text.isascii():
        text = _RE_INVISIBLE.sub("", text)
        text = ud.normalize("NFC", text)
    text = normalize_stem(text)
    # Mid-sentence hesitation ellipsis followed by lowercase becomes a comma pause.
    if "..." in text or "…" in text:
        text = _RE_ELLIPSIS_MID.sub(",", text)
    # Contextual Roman numerals (e.g. Chương IV, Thế kỷ XXI, Quận I).
    if _RE_ROMAN_CHAR.search(text):
        text = _RE_ROMAN.sub(lambda m: f"{m[1]}{m[2]}{_vi_int(str(_roman_to_int(m[3])))}" if m[3] else m[0], text)
    if _RE_ASCII_DIGIT.search(text):
        # Dotted leading-zero digit groups (e.g. phone numbers 0912.345.678).
        if "." in text:
            text = _RE_PHONE_DOT.sub(
                lambda m: ", ".join(" ".join(_DIGITS[int(c)] for c in g) for g in m[1].split(".")),
                text,
            )
        if "/" in text or "-" in text:
            text = _RE_DATE_ISO.sub(
                lambda m: f"{_vi_int(str(int(m[3])))} tháng {_vi_month(int(m[2]))} năm {_vi_int(m[1])}",
                text,
            )
            text = _RE_DATE_FULL.sub(
                lambda m: f"{_vi_int(str(int(m[1])))} tháng {_vi_month(int(m[2]))} năm {_vi_int(m[3])}",
                text,
            )
        if "/" in text:
            # Short dates dd/mm after Vietnamese date context (e.g. ngày 30/4 và 2/9).
            text = _RE_DATE_SHORT1.sub(_date_short, text)
            text = _RE_DATE_SHORT2.sub(_date_short, text)
        if "h" in text or "H" in text:
            text = _RE_TIME_HM.sub(
                lambda m: f"{_vi_int(str(int(m[1])))} giờ" + ("" if int(m[2]) == 0 else f" {_vi_int(str(int(m[2])))} phút"),
                text,
            )
            text = _RE_TIME_H.sub(lambda m: f"{_vi_int(str(int(m[1])))} giờ", text)
        if ":" in text:
            text = _RE_TIME_COLON.sub(
                lambda m: f"{_vi_int(str(int(m[1])))} giờ"
                + ("" if int(m[2]) == 0 and (not m[3] or int(m[3]) == 0) else f" {_vi_int(str(int(m[2])))} phút")
                + (f" {_vi_int(str(int(m[3])))} giây" if m[3] and int(m[3]) else ""),
                text,
            )
        if "-" in text or "–" in text or "—" in text:
            text = _RE_RANGE.sub(
                lambda m: f"{_vi_num(m[1])}{' phần trăm' if m[2] else ''} đến {_vi_num(m[3])}{' phần trăm' if m[4] else ''}",
                text,
            )
        if "%" in text:
            text = _RE_PCT.sub(lambda m: f"{_vi_num(m[1])} phần trăm", text)
        if "." in text or "," in text:
            text = _RE_THOUS_DEC_VI.sub(
                lambda m: f"{_vi_num(m[1])} phẩy {_vi_frac(m[2])}", text
            )
            text = _RE_THOUS_DEC_EN.sub(
                lambda m: f"{_vi_num(m[1].replace(',', ''))} phẩy {_vi_frac(m[2])}", text
            )
            text = _RE_THOUS.sub(lambda m: _vi_num(m[1]), text)
            text = _RE_DEC.sub(lambda m: _vi_num(m[1]), text)
        if "-" in text:
            text = _RE_NEG.sub(lambda m: _vi_num(m[1]), text)
        text = _RE_INT.sub(lambda m: _vi_int(m[1]), text)
    if "-" in text:
        text = _RE_HYPHEN.sub(" ", text)
    return text


@lru_cache(maxsize=1)
def _english() -> dict[str, list[list[str]]]:
    try:
        import cmudict
    except ImportError:
        _LOG.warning("Install cmudict for English word lookup. Using spelling instead.")
        return {}
    return cmudict.dict()


def _approximate(word: str, symbols: Container[str]) -> list[str]:
    """Approximate a CMU pronunciation using legal onset/rhyme combinations."""
    variants = _english().get(word)
    if not variants:
        return []
    phones = [ph.rstrip("012") for ph in variants[0]]
    vowels = [i for i, ph in enumerate(phones) if ph in _VOWEL]
    result = []
    for j, i in enumerate(vowels):
        end = vowels[j + 1] - 1 if j + 1 < len(vowels) else len(phones)
        if j == 0 and i >= 2:
            c2, c1 = phones[i - 2], phones[i - 1]
            if c2 == "S" and c1 in ("T", "P", "K", "M", "N", "L"):
                result.append(_CLUSTER[c2])
            elif c2 in ("P", "B", "K", "F", "G") and c1 in ("R", "L"):
                result.append(_CLUSTER[c2])
        start = _INITIAL.get(phones[i - 1], "") if i else ""
        if j == 0 and i >= 2 and phones[i - 2] == "T" and phones[i - 1] == "R":
            start = "tr"
        vowel = _VOWEL[phones[i]]
        if j == len(vowels) - 1 and phones[i] in ("AH", "IH") and i + 1 < len(phones) and phones[i + 1] == "L":
            result.append(start + "ồ")
            continue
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


def _lexicon(path: Union[str, Path]) -> dict[str, list[str]]:
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not all(
        isinstance(v, str) and _RE_LEXICON_KEY.fullmatch(ud.normalize("NFC", k)) and v.strip() for k, v in data.items()
    ):
        raise ValueError("Expected a JSON object mapping names to Vietnamese readings")
    return {ud.normalize("NFC", k): ud.normalize("NFC", v.lower()).split()
            for k, v in data.items()}


def _spell(word: str, strict: bool = False) -> list[str]:
    parts = []
    for char in word:
        if char.isdecimal():
            parts.append(_DIGITS[int(char)])
        elif char.isalpha():
            base = ud.normalize("NFD", char.replace("đ", "d"))[0]
            if base in _LETTERS:
                parts.extend(_LETTERS[base].split())
            elif strict:
                raise ValueError(f"Unsupported letter U+{ord(char):04X}. Add a lexicon entry.")
            else:
                _LOG.warning("Skipping unsupported letter U+%04X in %r", ord(char), word)
        elif strict:
            raise ValueError(f"Unsupported character U+{ord(char):04X}")
        else:
            _LOG.warning("Skipping unsupported character U+%04X in %r", ord(char), word)
    return parts


# Include combining marks so decomposed Vietnamese works without normalizing
# an entire book. Underscores are separators except in explicit overrides.
# Keep Latin/Vietnamese words separate from adjacent non-Latin scripts or symbols.
_PARTS = re.compile(
    r"[A-Za-z0-9_\u00c0-\u024f\u1e00-\u1eff\u0300-\u036f]+|\s+|[^\w\s]|[^\WA-Za-z0-9_\u00c0-\u024f\u1e00-\u1eff\u0300-\u036f]+"
)
_PUNCTUATION = ".,-"


class VietnamesePhonemizer:
    """One validated snapshot per voice. Inputs are complete phrases or lines."""

    def __init__(self, symbols: Iterable[str],
                 lexicon: Optional[Union[str, Path]] = None,
                 strict: Optional[bool] = None) -> None:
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
        self._lex_re = (
            re.compile(
                r"(?<![\w\u0300-\u036f])("
                + "|".join(re.escape(k) for k in sorted(self.names, key=len, reverse=True))
                + r")(?![\w\u0300-\u036f])"
            )
            if self.names
            else None
        )
        # A per-instance bounded cache, without a reference back to the voice.
        inventory = self.symbols

        @lru_cache(maxsize=4096)
        def encode(word: str) -> tuple[str, ...]:
            try:
                return tuple(_syllable(word, inventory))
            except ValueError:
                return ()

        self._encode = encode

    def _word(self, token: str) -> Iterator[Sequence[str]]:
        word = token.lower()
        words: Sequence[str]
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
            if repaired := _repair_vi(word, self.symbols):
                _LOG.warning("Repaired malformed Vietnamese syllable %r", token)
                yield repaired
                return
            words = []
            acronym = token.isupper() and 2 <= len(token) <= 4 and word.isascii() and word.isalpha()
            if word.isascii() and word.isalpha() and not acronym:
                words = _approximate(word, self.symbols)
            elif word.isalpha() and not acronym:
                folded = "".join(c for c in ud.normalize("NFKD", word) if not ud.combining(c))
                if folded.isascii() and folded.isalpha():
                    words = _approximate(folded, self.symbols)
            if not words:
                if not word.isdecimal() and not acronym:
                    _LOG.warning("Spelling unrecognized token %r", token)
                words = _spell(word, strict=self.strict)
        for part in words:
            yield self._encode(part) or _syllable(part, self.symbols)

    def iter_sentences(self, text: str) -> Iterator[list[str]]:
        """Keep only the current sentence. Limit repeated punctuation and words."""
        if not self.strict:
            if self._lex_re is not None:
                saved: list[str] = []

                def _hold(m: re.Match[str]) -> str:
                    saved.append(m[0])
                    return _pua_encode(len(saved) - 1)

                text = self._lex_re.sub(_hold, text)
                text = _normalize_vi(text)
                if saved:
                    text = _RE_LEX_HOLD.sub(
                        lambda m: saved[idx] if (idx := _pua_decode(m[1])) < len(saved) else m[0],
                        text,
                    )
            else:
                text = _normalize_vi(text)
        tokens: list[str] = []
        count = 0
        break_at: Optional[tuple[int, int]] = None
        have_speech = False
        for match in _PARTS.finditer(text):
            raw = match[0]
            if raw.isspace():
                if "\n" in raw and tokens:
                    yield tokens
                    tokens, count, break_at = [], 0, None
                continue
            if len(raw) > 1024:
                raise ValueError(f"Word too long at character {match.start()}")
            part = ud.normalize("NFC", raw).translate(_PUNCT)
            if not part:
                continue
            if part in _PUNCTUATION:
                if part == "-":
                    part = ","
                if tokens:
                    if tokens[-1] in _PUNCTUATION:
                        if part == ".":
                            tokens[-1] = "."
                    else:
                        tokens.append(part)
                    if part == "." or (part == "," and count >= 25):
                        yield tokens
                        tokens, count, break_at = [], 0, None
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
                if 20 <= count < 50 and token.lower() in _BREAK_BEFORE and tokens:
                    break_at = (len(tokens), count)
                for encoded in self._word(token):
                    if count >= 50:
                        if break_at is not None:
                            pos, used = break_at
                            chunk = tokens[:pos]
                            if chunk and chunk[-1] not in _PUNCTUATION:
                                chunk.append(",")
                            yield chunk
                            rest = tokens[pos:]
                            if rest and rest[0] == " ":
                                rest = rest[1:]
                            tokens, count, break_at = rest, count - used, None
                        else:
                            yield tokens
                            tokens, count, break_at = [], 0, None
                    if tokens:
                        tokens.append(" ")
                    tokens.extend(encoded)
                    count += 1
                    have_speech = True
        if tokens:
            yield tokens
        if not have_speech and text.strip():
            if self.strict:
                raise ValueError("Vietnamese input contains no speakable words")
            _LOG.warning("Skipping non-speakable input %r", text.strip()[:40])

    def phonemize(self, text: str) -> list[list[str]]:
        return list(self.iter_sentences(text))


def phonemize_vietnamese(text: str, symbols: Iterable[str]) -> list[list[str]]:
    """List-returning API for callers without a persistent PiperVoice."""
    return VietnamesePhonemizer(symbols).phonemize(text)
