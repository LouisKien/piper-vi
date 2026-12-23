"""Vietnamese spoken normalization for Math, Physics, Chemistry and Biology notation."""

import re

# Vietnamese letter readings used in STEM formulas (distinct from English spelling).
_VI_LETTER = {
    "a": "a", "b": "bê", "c": "xê", "d": "đê", "e": "e", "f": "ép", "g": "gờ",
    "h": "hát", "i": "i", "j": "gi", "k": "ca", "l": "lờ", "m": "mờ", "n": "en",
    "o": "ô", "p": "pê", "q": "quy", "r": "rờ", "s": "ét", "t": "tê", "u": "u",
    "v": "vê", "w": "vê kép", "x": "ích", "y": "i", "z": "dét",
}

_SUB_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUP_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")

# 24 Greek letters (lower & upper). μ/Ω are disambiguated when used as SI units.
_GREEK = {
    "α": "an pha", "Α": "an pha",
    "β": "bê ta", "Β": "bê ta",
    "γ": "gam ma", "Γ": "gam ma",
    "δ": "đen ta", "Δ": "đen ta",
    "ε": "ép xi lon", "Ε": "ép xi lon", "ϵ": "ép xi lon",
    "ζ": "dê ta", "Ζ": "dê ta",
    "η": "ê ta", "Η": "ê ta",
    "θ": "thê ta", "Θ": "thê ta", "ϑ": "thê ta",
    "ι": "i ô ta", "Ι": "i ô ta",
    "κ": "cáp pa", "Κ": "cáp pa",
    "λ": "lam đa", "Λ": "lam đa",
    "μ": "mi uy", "µ": "mi uy", "Μ": "mi uy",
    "ν": "nuy", "Ν": "nuy",
    "ξ": "xi", "Ξ": "xi",
    "ο": "ô mi cờ rôn", "Ο": "ô mi cờ rôn",
    "π": "pi", "Π": "pi",
    "ρ": "rô", "Ρ": "rô",
    "σ": "xích ma", "ς": "xích ma", "Σ": "xích ma",
    "τ": "tau", "Τ": "tau",
    "υ": "úp xi lon", "Υ": "úp xi lon",
    "φ": "phi", "ϕ": "phi", "Φ": "phi",
    "χ": "khi", "Χ": "khi",
    "ψ": "pờ xi", "Ψ": "pờ xi",
    "ω": "ô mê ga", "Ω": "ô mê ga",
}

_FRACTIONS = {
    "½": "một phần hai", "⅓": "một phần ba", "⅔": "hai phần ba",
    "¼": "một phần tư", "¾": "ba phần tư", "⅕": "một phần năm",
    "⅖": "hai phần năm", "⅗": "ba phần năm", "⅘": "bốn phần năm",
    "⅙": "một phần sáu", "⅚": "năm phần sáu", "⅛": "một phần tám",
    "⅜": "ba phần tám", "⅝": "năm phần tám", "⅞": "bảy phần tám",
}

_MATH_SYMBOLS = {
    "±": "cộng trừ", "×": "nhân", "÷": "chia",
    "≈": "xấp xỉ", "≠": "khác", "≤": "nhỏ hơn hoặc bằng", "≥": "lớn hơn hoặc bằng",
    "∞": "vô cực", "√": "căn bậc hai của", "∛": "căn bậc ba của",
    "∑": "tổng", "∏": "tích", "∫": "tích phân", "∂": "đạo hàm riêng",
    "∈": "thuộc", "∉": "không thuộc", "⊂": "là tập con của", "⊆": "là tập con của",
    "∪": "hợp", "∩": "giao", "∀": "với mọi", "∃": "tồn tại",
    "⇒": "suy ra", "⇔": "tương đương", "⊥": "vuông góc với", "∥": "song song với",
    "∠": "góc", "‰": "phần nghìn",
    "⇌": "thuận nghịch", "⇄": "thuận nghịch",
    "ℕ": "tập số tự nhiên", "ℤ": "tập số nguyên", "ℚ": "tập số hữu tỷ",
    "ℝ": "tập số thực", "ℂ": "tập số phức",
    "♂": "đực", "♀": "cái",
}

# Case-sensitive units that only activate immediately after a number.
_UNITS_CS = {
    # Kinematics & compound SI
    "km/h": "ki lô mét trên giờ", "m/s²": "mét trên giây bình phương", "m/s": "mét trên giây",
    "cm/s": "xăng ti mét trên giây", "rad/s": "ra đi an trên giây", "rpm": "vòng trên phút",
    # Area & volume
    "km²": "ki lô mét vuông", "m²": "mét vuông", "dm²": "đê xi mét vuông",
    "cm²": "xăng ti mét vuông", "mm²": "mi li mét vuông", "ha": "héc ta",
    "km³": "ki lô mét khối", "m³": "mét khối", "dm³": "đê xi mét khối",
    "cm³": "xăng ti mét khối", "mm³": "mi li mét khối",
    # Chemistry & biology concentrations / medical
    "g/cm³": "gam trên xăng ti mét khối", "kg/m³": "ki lô gam trên mét khối",
    "g/mol": "gam trên mon", "mol/L": "mon trên lít", "mol/l": "mon trên lít",
    "mmol/L": "mi li mon trên lít", "mmol/l": "mi li mon trên lít",
    "mg/dL": "mi li gam trên đê xi lít", "mg/dl": "mi li gam trên đê xi lít",
    "g/dL": "gam trên đê xi lít", "g/dl": "gam trên đê xi lít",
    "mg/mL": "mi li gam trên mi li lít", "mg/ml": "mi li gam trên mi li lít",
    "mg/L": "mi li gam trên lít", "mg/l": "mi li gam trên lít",
    "g/L": "gam trên lít", "g/l": "gam trên lít",
    "mmHg": "mi li mét thủy ngân", "bpm": "nhịp trên phút",
    "IU": "đơn vị quốc tế", "CFU": "đơn vị hình thành khuẩn lạc",
    "kDa": "ki lô đan tôn", "Da": "đan tôn", "kbp": "ki lô cặp ba dơ", "bp": "cặp ba dơ",
    "mol": "mon", "mmol": "mi li mon", "μmol": "mi cờ rô mon", "µmol": "mi cờ rô mon",
    "ppm": "phần triệu", "ppb": "phần tỷ",
    # Length, mass, time, volume
    "km": "ki lô mét", "dm": "đê xi mét", "cm": "xăng ti mét", "mm": "mi li mét",
    "μm": "mi cờ rô mét", "µm": "mi cờ rô mét", "nm": "na nô mét", "pm": "pi cô mét",
    "Å": "ăng xơ tơ rôm",
    "kg": "ki lô gam", "mg": "mi li gam", "μg": "mi cờ rô gam", "µg": "mi cờ rô gam", "ng": "na nô gam",
    "mL": "mi li lít", "ml": "mi li lít", "μL": "mi cờ rô lít", "µL": "mi cờ rô lít",
    "μl": "mi cờ rô lít", "µl": "mi cờ rô lít",
    "ms": "mi li giây", "μs": "mi cờ rô giây", "µs": "mi cờ rô giây", "ns": "na nô giây",
    # Force, pressure, energy, power
    "kN": "ki lô niu tơn", "N": "niu tơn",
    "MPa": "mê ga pát can", "kPa": "ki lô pát can", "hPa": "héc tô pát can", "Pa": "pát can",
    "atm": "át mốt phe", "bar": "ba",
    "MJ": "mê ga giun", "kJ": "ki lô giun", "J": "giun",
    "kcal": "ki lô ca lo", "cal": "ca lo",
    "GeV": "gi ga ê lếch tơ rông vôn", "MeV": "mê ga ê lếch tơ rông vôn",
    "keV": "ki lô ê lếch tơ rông vôn", "eV": "ê lếch tơ rông vôn",
    "kWh": "ki lô oát giờ", "Wh": "oát giờ",
    "GW": "gi ga oát", "MW": "mê ga oát", "kW": "ki lô oát", "mW": "mi li oát", "W": "oát",
    # Electricity, magnetism, waves, acoustics, data
    "kV": "ki lô vôn", "mV": "mi li vôn", "V": "vôn",
    "mAh": "mi li am pe giờ", "Ah": "am pe giờ",
    "mA": "mi li am pe", "μA": "mi cờ rô am pe", "µA": "mi cờ rô am pe", "A": "am pe",
    "MΩ": "mê ga ôm", "kΩ": "ki lô ôm", "Ω": "ôm",
    "μF": "mi cờ rô pha ra", "µF": "mi cờ rô pha ra", "nF": "na nô pha ra", "pF": "pi cô pha ra", "F": "pha ra",
    "C": "cu lông", "H": "hen ri", "T": "tét la", "K": "ken vin",
    "GHz": "gi ga héc", "MHz": "mê ga héc", "kHz": "ki lô héc", "Hz": "héc",
    "dB": "đê xi ben", "lm": "lu men", "lx": "lúc", "Bq": "béc cơ ren", "Sv": "xi vớt",
    "Gbps": "gi ga bít trên giây", "Mbps": "mê ga bít trên giây", "kbps": "ki lô bít trên giây",
    "TB": "tê ra bai", "GB": "gi ga bai", "MB": "mê ga bai", "KB": "ki lô bai",
    # Single lowercase SI units (matched only right after a number)
    "m": "mét", "g": "gam", "L": "lít", "l": "lít", "s": "giây",
}

# Case-sensitive biological / chemical terms.
_STEM_TERMS = {
    "pH": "pê hát", "pKa": "pê ca a", "pOH": "pê ô hát",
    "ADN": "a đê en", "DNA": "đê en a", "ARN": "a rờ en", "RNA": "rờ en a",
    "mRNA": "mờ rờ en a", "tRNA": "tê rờ en a", "rRNA": "rờ rờ en a",
    "ATP": "a tê pê", "ADP": "a đê pê", "NADH": "en a đê hát",
    "BMI": "bê em i", "ECG": "e xê gê", "MRI": "em a ai",
}

_NUM = r"-?\d+(?:[.,]\d+)?"
_UNIT_ALT = "|".join(re.escape(k) for k in sorted(_UNITS_CS, key=len, reverse=True))
_TERM_ALT = "|".join(re.escape(k) for k in sorted(_STEM_TERMS, key=len, reverse=True))
_GREEK_ALT = "|".join(re.escape(k) for k in _GREEK)
_FRAC_ALT = "|".join(re.escape(k) for k in _FRACTIONS)
_MATH_ALT = "|".join(re.escape(k) for k in _MATH_SYMBOLS)

_RE_BP = re.compile(r"(?<![\w.])(\d{2,3})/(\d{2,3})\s*mmHg(?![\w\u0300-\u036f])")
_RE_TEMP = re.compile(rf"(?<![\w.])({_NUM})\s*°\s*([CF])(?![\w\u0300-\u036f])")
_RE_DEG = re.compile(rf"(?<![\w.])({_NUM})\s*°(?![\w\u0300-\u036f])")
_RE_UNIT = re.compile(rf"(?<![\w.])({_NUM})\s*({_UNIT_ALT})(?![\w\u0300-\u036f/²³])")
_RE_UNIT_SUP = re.compile(
    rf"(?<![\w.])({_NUM})\s*(" + "|".join(re.escape(k) for k in sorted(_UNITS_CS, key=len, reverse=True) if "²" in k or "³" in k) + r")(?![\w\u0300-\u036f/²³])"
)
_RE_MAG = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)×(?!\s*\d)")
_RE_CHEM_FORMULA = re.compile(
    r"(?<![A-Za-zÀ-ỹđ])(?:(?:[A-Z][a-z]?|\([A-Za-z₀-₉]+\))[₀-₉]*)+(?:[₀-₉]+)(?:(?:[A-Z][a-z]?|\([A-Za-z₀-₉]+\))[₀-₉]*)*(?![A-Za-zÀ-ỹđ])"
)
_RE_CHEM_PART = re.compile(r"\(([A-Za-z₀-₉]+)\)([₀-₉]*)|([A-Z][a-z]?)([₀-₉]*)")
_RE_VAR_SUB = re.compile(r"(?<![A-Za-zÀ-ỹđ])([A-Za-z])([₀-₉]+)(?![A-Za-zÀ-ỹđ])")
_RE_CHEM_ARROW = re.compile(r"\s*→\s*")
_RE_GAS_PPT = re.compile(r"([↑↓])")
_RE_TERMS = re.compile(rf"(?<![\w\u0300-\u036f])({_TERM_ALT})(?![\w\u0300-\u036f])")
_RE_SUP_NUM = re.compile(r"([⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+)")
_RE_SUP_N = re.compile(r"ⁿ")
_RE_VAR_POWER = re.compile(r"(?<![A-Za-zÀ-ỹđ])([a-zA-Z])(?=(?:[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+|ⁿ))")
_RE_GREEK = re.compile(rf"({_GREEK_ALT})")
_RE_FRAC = re.compile(rf"({_FRAC_ALT})")
_RE_MATH_SYM = re.compile(rf"({_MATH_ALT})")
_RE_MATH_OP = re.compile(r"(?<=\S)\s*([+=<>])\s*(?=\S)")
_RE_ASCII_VAR_OP = re.compile(r"(?<![A-Za-zÀ-ỹđ])([a-zA-Z])(?=\s+(?:cộng|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn|xấp xỉ|thuộc|vuông góc|song song|suy ra|tiến tới))")
_RE_OP_ASCII_VAR = re.compile(r"(\b(?:cộng|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn|xấp xỉ|của|tiến tới)\s+)([a-zA-Z])(?![A-Za-zÀ-ỹđ])")
_RE_MULTI_SPACE = re.compile(r" {2,}")


def _spell_chem_group(group: str) -> str:
    out: list[str] = []
    for m in _RE_CHEM_PART.finditer(group):
        if m[1]:
            inner = _spell_chem_group(m[1])
            count = m[2].translate(_SUB_DIGITS)
            out.append(inner + (f" {count} lần" if count else ""))
        elif m[3]:
            for ch in m[3].lower():
                out.append(_VI_LETTER[ch])
            if m[4]:
                out.append(m[4].translate(_SUB_DIGITS))
    return " ".join(out)


def _expand_sup(m: re.Match[str]) -> str:
    raw = m[1].translate(_SUP_DIGITS)
    if raw == "2":
        return " bình phương "
    if raw == "3":
        return " lập phương "
    if raw.startswith("-"):
        return f" mũ âm {raw[1:]} "
    if raw.startswith("+"):
        return f" mũ dương {raw[1:]} "
    return f" mũ {raw} "


def normalize_stem(text: str) -> str:
    """Expand Math, Physics, Chemistry and Biology symbols/units into Vietnamese."""
    has_chem = bool(_RE_CHEM_FORMULA.search(text)) or ("⇌" in text) or ("⇄" in text)

    # 1. Blood pressure (120/80 mmHg), temperature (°C/°F), angle degrees (°), units.
    text = _RE_BP.sub(r"\1 trên \2 mi li mét thủy ngân", text)
    text = _RE_TEMP.sub(
        lambda m: f"{m[1]} độ {'xê' if m[2] == 'C' else 'ép'}",
        text,
    )
    text = _RE_DEG.sub(r"\1 độ", text)
    # Match area/volume/acceleration units containing ²/³ before expanding bare exponents.
    text = _RE_UNIT_SUP.sub(lambda m: f"{m[1]} {_UNITS_CS[m[2]]}", text)
    text = _RE_MAG.sub(r"\1 lần", text)

    # 2. Chemistry formulas with Unicode subscripts (H₂O, CO₂, H₂SO₄, Ca(OH)₂).
    text = _RE_CHEM_FORMULA.sub(lambda m: f" {_spell_chem_group(m[0])} ", text)
    text = _RE_VAR_SUB.sub(
        lambda m: f" {_VI_LETTER[m[1].lower()]} {m[2].translate(_SUB_DIGITS)} ",
        text,
    )
    if "→" in text:
        arrow_word = " tạo thành " if has_chem else (" tiến tới " if "∞" in text else " suy ra ")
        text = _RE_CHEM_ARROW.sub(arrow_word, text)
    text = _RE_GAS_PPT.sub(lambda m: " bay hơi " if m[1] == "↑" else " kết tủa ", text)

    # 3. Biology / chemistry standard terms (pH, mRNA, ADN, ATP...).
    text = _RE_TERMS.sub(lambda m: f" {_STEM_TERMS[m[1]]} ", text)

    # 4. Exponents and superscripts (x², 10⁻³, xⁿ), then remaining units (e.g. 10⁸ m/s).
    text = _RE_VAR_POWER.sub(lambda m: f"{_VI_LETTER[m[1].lower()]}", text)
    text = _RE_SUP_NUM.sub(_expand_sup, text)
    text = _RE_SUP_N.sub(" mũ en ", text)
    text = _RE_UNIT.sub(lambda m: f"{m[1]} {_UNITS_CS[m[2]]}", text)

    # 5. Greek letters, Unicode fractions and math operators.
    text = _RE_GREEK.sub(lambda m: f" {_GREEK[m[1]]} ", text)
    text = _RE_FRAC.sub(lambda m: f" {_FRACTIONS[m[1]]} ", text)
    text = _RE_MATH_SYM.sub(lambda m: f" {_MATH_SYMBOLS[m[1]]} ", text)
    text = _RE_MATH_OP.sub(
        lambda m: {"+": " cộng ", "=": " bằng ", "<": " nhỏ hơn ", ">": " lớn hơn "}[m[1]],
        text,
    )
    # Single-letter math variables adjacent to math operators (a + b = c, √x).
    text = _RE_ASCII_VAR_OP.sub(lambda m: _VI_LETTER[m[1].lower()], text)
    text = _RE_OP_ASCII_VAR.sub(lambda m: f"{m[1]}{_VI_LETTER[m[2].lower()]}", text)

    return _RE_MULTI_SPACE.sub(" ", text)

