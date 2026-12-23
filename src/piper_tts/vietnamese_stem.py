"""Vietnamese spoken normalization for STEM, Computer Science and Social Sciences."""

import re

# Vietnamese letter readings used in STEM & CS formulas (distinct from English spelling).
_VI_LETTER = {
    "a": "a", "b": "bê", "c": "xê", "d": "đê", "e": "e", "f": "ép", "g": "gờ",
    "h": "hát", "i": "i", "j": "gi", "k": "ca", "l": "lờ", "m": "mờ", "n": "en",
    "o": "ô", "p": "pê", "q": "quy", "r": "rờ", "s": "ét", "t": "tê", "u": "u",
    "v": "vê", "w": "vê kép", "x": "ích", "y": "i", "z": "dét",
}

_SUB_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUP_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_SUP_CHARGE_NUM = str.maketrans("²³⁴⁵⁶⁷⁸⁹", "23456789")
_COMPASS = {
    "B": "bắc", "N": "nam", "Đ": "đông", "T": "tây",
    "E": "đông", "W": "tây", "S": "nam",
}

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
    "±": "cộng trừ", "∓": "trừ cộng", "×": "nhân", "÷": "chia", "−": "trừ",
    "≈": "xấp xỉ", "≠": "khác", "≤": "nhỏ hơn hoặc bằng", "≥": "lớn hơn hoặc bằng",
    "≡": "tương đương", "≅": "bằng nhau", "∼": "đồng dạng với", "∝": "tỉ lệ thuận với",
    "∞": "vô cực", "√": "căn bậc hai của", "∛": "căn bậc ba của", "∜": "căn bậc bốn của",
    "∑": "tổng", "∏": "tích", "∫": "tích phân", "∬": "tích phân kép",
    "∭": "tích phân ba", "∮": "tích phân đường", "∂": "đạo hàm riêng", "∇": "na bờ la",
    "∈": "thuộc", "∉": "không thuộc", "⊂": "là tập con của", "⊆": "là tập con của",
    "⊄": "không là tập con của", "⊃": "chứa", "⊇": "chứa",
    "∪": "hợp", "∩": "giao", "∅": "tập rỗng",
    "∀": "với mọi", "∃": "tồn tại", "∄": "không tồn tại",
    "⇒": "suy ra", "⇔": "tương đương", "∴": "suy ra", "∵": "vì",
    "∧": "và", "∨": "hoặc", "¬": "phủ định",
    "⊥": "vuông góc với", "∥": "song song với", "∠": "góc", "∟": "góc vuông", "△": "tam giác",
    "‰": "phần nghìn", "ħ": "hát gạch",
    "⇌": "thuận nghịch", "⇄": "thuận nghịch",
    "ℕ": "tập số tự nhiên", "ℤ": "tập số nguyên", "ℚ": "tập số hữu tỷ",
    "ℝ": "tập số thực", "ℂ": "tập số phức",
    "♂": "đực", "♀": "cái", "©": "bản quyền",
}

# Compound units with dots or negative exponents (matched before generic dot/exponent rules).
_COMPOUND_DOT_SUP_UNITS = {
    "m·s⁻²": "mét trên giây bình phương", "m⋅s⁻²": "mét trên giây bình phương",
    "m·s⁻¹": "mét trên giây", "m⋅s⁻¹": "mét trên giây",
    "km·h⁻¹": "ki lô mét trên giờ", "km⋅h⁻¹": "ki lô mét trên giờ",
    "kg·m⁻³": "ki lô gam trên mét khối", "kg⋅m⁻³": "ki lô gam trên mét khối",
    "g·cm⁻³": "gam trên xăng ti mét khối", "g⋅cm⁻³": "gam trên xăng ti mét khối",
    "g·mol⁻¹": "gam trên mon", "g⋅mol⁻¹": "gam trên mon",
    "mol·L⁻¹": "mon trên lít", "mol·l⁻¹": "mon trên lít",
    "mol⋅L⁻¹": "mon trên lít", "mol⋅l⁻¹": "mon trên lít",
    "kJ·mol⁻¹": "ki lô giun trên mon", "kJ⋅mol⁻¹": "ki lô giun trên mon",
    "J·mol⁻¹": "giun trên mon", "J⋅mol⁻¹": "giun trên mon",
    "W·m⁻²": "oát trên mét vuông", "W⋅m⁻²": "oát trên mét vuông",
    "N·m": "niu tơn mét", "N⋅m": "niu tơn mét",
    "Ω·m": "ôm mét", "Ω⋅m": "ôm mét",
    "kW·h": "ki lô oát giờ", "kW⋅h": "ki lô oát giờ",
    "s⁻¹": "trên giây",
    "m/s²": "mét trên giây bình phương", "m/s^2": "mét trên giây bình phương",
    "W/m²": "oát trên mét vuông", "W/m^2": "oát trên mét vuông",
    "người/km²": "người trên ki lô mét vuông", "người/km^2": "người trên ki lô mét vuông",
    "m³/s": "mét khối trên giây", "m^3/s": "mét khối trên giây",
    "g/cm³": "gam trên xăng ti mét khối", "g/cm^3": "gam trên xăng ti mét khối",
    "kg/m³": "ki lô gam trên mét khối", "kg/m^3": "ki lô gam trên mét khối",
    "km²": "ki lô mét vuông", "km^2": "ki lô mét vuông",
    "m²": "mét vuông", "m^2": "mét vuông",
    "dm²": "đê xi mét vuông", "dm^2": "đê xi mét vuông",
    "cm²": "xăng ti mét vuông", "cm^2": "xăng ti mét vuông",
    "mm²": "mi li mét vuông", "mm^2": "mi li mét vuông",
    "km³": "ki lô mét khối", "km^3": "ki lô mét khối",
    "m³": "mét khối", "m^3": "mét khối",
    "dm³": "đê xi mét khối", "dm^3": "đê xi mét khối",
    "cm³": "xăng ti mét khối", "cm^3": "xăng ti mét khối",
    "mm³": "mi li mét khối", "mm^3": "mi li mét khối",
}

# Case-sensitive units that only activate immediately after a number.
_UNITS_CS = {
    # Kinematics & compound SI
    "km/h": "ki lô mét trên giờ", "m/s": "mét trên giây",
    "cm/s": "xăng ti mét trên giây", "mm/s": "mi li mét trên giây",
    "rad/s": "ra đi an trên giây", "rpm": "vòng trên phút",
    "J/kg": "giun trên ki lô gam", "V/m": "vôn trên mét", "A/m": "am pe trên mét",
    "ha": "héc ta", "tấn/ha": "tấn trên héc ta", "tạ/ha": "tạ trên héc ta",
    "mm/năm": "mi li mét trên năm",
    # Chemistry & biology concentrations / medical
    "kJ/mol": "ki lô giun trên mon", "J/mol": "giun trên mon",
    "g/mol": "gam trên mon", "mol/kg": "mon trên ki lô gam",
    "mol/L": "mon trên lít", "mol/l": "mon trên lít",
    "mmol/L": "mi li mon trên lít", "mmol/l": "mi li mon trên lít",
    "mEq/L": "mi li đương lượng trên lít", "mEq/l": "mi li đương lượng trên lít",
    "mOsm/kg": "mi li ót mon trên ki lô gam",
    "mg/dL": "mi li gam trên đê xi lít", "mg/dl": "mi li gam trên đê xi lít",
    "g/dL": "gam trên đê xi lít", "g/dl": "gam trên đê xi lít",
    "μg/dL": "mi cờ rô gam trên đê xi lít", "µg/dL": "mi cờ rô gam trên đê xi lít",
    "mg/mL": "mi li gam trên mi li lít", "mg/ml": "mi li gam trên mi li lít",
    "μg/mL": "mi cờ rô gam trên mi li lít", "µg/mL": "mi cờ rô gam trên mi li lít",
    "ng/mL": "na nô gam trên mi li lít", "ng/ml": "na nô gam trên mi li lít",
    "pg/mL": "pi cô gam trên mi li lít", "pg/ml": "pi cô gam trên mi li lít",
    "mg/L": "mi li gam trên lít", "mg/l": "mi li gam trên lít",
    "μg/L": "mi cờ rô gam trên lít", "µg/L": "mi cờ rô gam trên lít",
    "g/L": "gam trên lít", "g/l": "gam trên lít",
    "mg/kg": "mi li gam trên ki lô gam", "μg/kg": "mi cờ rô gam trên ki lô gam",
    "µg/kg": "mi cờ rô gam trên ki lô gam", "mL/kg": "mi li lít trên ki lô gam",
    "IU/mL": "đơn vị quốc tế trên mi li lít", "IU/L": "đơn vị quốc tế trên lít",
    "U/L": "đơn vị trên lít",
    "mmHg": "mi li mét thủy ngân", "bpm": "nhịp trên phút",
    "IU": "đơn vị quốc tế", "CFU": "đơn vị hình thành khuẩn lạc",
    "kDa": "ki lô đan tôn", "Da": "đan tôn", "kbp": "ki lô cặp ba dơ", "bp": "cặp ba dơ",
    "mol": "mon", "mmol": "mi li mon", "μmol": "mi cờ rô mon", "µmol": "mi cờ rô mon",
    "ppm": "phần triệu", "ppb": "phần tỷ", "M": "mô la",
    # Length, astronomy, mass, time, volume
    "km": "ki lô mét", "dm": "đê xi mét", "cm": "xăng ti mét", "mm": "mi li mét",
    "μm": "mi cờ rô mét", "µm": "mi cờ rô mét", "nm": "na nô mét", "pm": "pi cô mét",
    "Å": "ăng xơ tơ rôm", "Å": "ăng xơ tơ rôm",
    "ly": "năm ánh sáng", "AU": "đơn vị thiên văn", "pc": "pác xéc",
    "kg": "ki lô gam", "mg": "mi li gam", "μg": "mi cờ rô gam", "µg": "mi cờ rô gam", "ng": "na nô gam",
    "mL": "mi li lít", "ml": "mi li lít", "μL": "mi cờ rô lít", "µL": "mi cờ rô lít",
    "μl": "mi cờ rô lít", "µl": "mi cờ rô lít",
    "ms": "mi li giây", "μs": "mi cờ rô giây", "µs": "mi cờ rô giây", "ns": "na nô giây",
    # Force, pressure, energy, power
    "kN": "ki lô niu tơn", "mN": "mi li niu tơn", "N": "niu tơn",
    "GPa": "gi ga pát can", "MPa": "mê ga pát can", "kPa": "ki lô pát can",
    "hPa": "héc tô pát can", "Pa": "pát can", "atm": "át mốt phe", "bar": "ba",
    "MJ": "mê ga giun", "kJ": "ki lô giun", "J": "giun",
    "Kcal": "ki lô ca lo", "kcal": "ki lô ca lo", "cal": "ca lo",
    "GeV": "gi ga ê lếch tơ rông vôn", "MeV": "mê ga ê lếch tơ rông vôn",
    "keV": "ki lô ê lếch tơ rông vôn", "eV": "ê lếch tơ rông vôn",
    "kWh": "ki lô oát giờ", "Wh": "oát giờ",
    "GW": "gi ga oát", "MW": "mê ga oát", "kW": "ki lô oát", "mW": "mi li oát", "W": "oát",
    # Electricity, magnetism, waves, optics, radiation
    "kV": "ki lô vôn", "mV": "mi li vôn", "V": "vôn",
    "mAh": "mi li am pe giờ", "Ah": "am pe giờ",
    "mA": "mi li am pe", "μA": "mi cờ rô am pe", "µA": "mi cờ rô am pe", "A": "am pe",
    "MΩ": "mê ga ôm", "kΩ": "ki lô ôm", "Ω": "ôm",
    "μF": "mi cờ rô pha ra", "µF": "mi cờ rô pha ra", "nF": "na nô pha ra", "pF": "pi cô pha ra", "F": "pha ra",
    "mC": "mi li cu lông", "μC": "mi cờ rô cu lông", "µC": "mi cờ rô cu lông", "nC": "na nô cu lông", "C": "cu lông",
    "mH": "mi li hen ri", "μH": "mi cờ rô hen ri", "µH": "mi cờ rô hen ri", "H": "hen ri",
    "mT": "mi li tét la", "μT": "mi cờ rô tét la", "µT": "mi cờ rô tét la", "T": "tét la",
    "Wb": "vê be", "cd": "can đê la", "rad": "ra đi an", "sr": "xơ tê ra đi an",
    "S": "xi men", "Gy": "gờ rây", "K": "ken vin",
    "GHz": "gi ga héc", "MHz": "mê ga héc", "kHz": "ki lô héc", "Hz": "héc",
    "dB": "đê xi ben", "lm": "lu men", "lx": "lúc", "Bq": "béc cơ ren", "Sv": "xi vớt",
    # Computer Science & data units
    "TFLOPS": "tê ra phờ lóp", "GFLOPS": "gi ga phờ lóp", "FLOPS": "phờ lóp",
    "Tbps": "tê ra bít trên giây", "Gbps": "gi ga bít trên giây",
    "Mbps": "mê ga bít trên giây", "kbps": "ki lô bít trên giây", "bps": "bít trên giây",
    "TiB": "tê bi bai", "GiB": "gi bi bai", "MiB": "mê bi bai", "KiB": "ki bi bai",
    "PB": "pê ta bai", "TB": "tê ra bai", "GB": "gi ga bai", "MB": "mê ga bai", "KB": "ki lô bai",
    "fps": "khung hình trên giây", "px": "pích xeo", "dpi": "đi pi ai",
    # Single lowercase SI units (matched only right after a number)
    "m": "mét", "g": "gam", "L": "lít", "l": "lít", "s": "giây",
}

# Unambiguous common chemical formulas without subscripts.
_PLAIN_CHEM = {
    "NaCl", "HCl", "NaOH", "KOH", "HBr", "KCl", "AgCl", "CuO", "FeO", "ZnO",
    "CaO", "MgO", "BaO", "NaBr", "KBr", "LiOH", "AgBr", "FeS", "CuS", "ZnS",
}

# Case-sensitive domain terms across Biology, Chemistry, CS and Social Sciences.
_DOMAIN_TERMS = {
    # Chemistry & Biology / Medicine
    "pH": "pê hát", "pKa": "pê ca a", "pOH": "pê ô hát",
    "ADN": "a đê en", "DNA": "đê en a", "ARN": "a rờ en", "RNA": "rờ en a",
    "mRNA": "mờ rờ en a", "tRNA": "tê rờ en a", "rRNA": "rờ rờ en a",
    "siRNA": "ét i rờ en a", "miRNA": "em i rờ en a", "cDNA": "xê đê en a",
    "ATP": "a tê pê", "ADP": "a đê pê", "AMP": "a em pê", "cAMP": "xê a em pê",
    "GTP": "gê tê pê", "NADH": "en a đê hát", "NADPH": "en a đê pê hát",
    "PCR": "pê xê rờ", "CRISPR": "cờ rít pơ",
    "IgG": "i gờ gê", "IgM": "i gờ em", "IgA": "i gờ a", "IgE": "i gờ e",
    "BMI": "bê em i", "ECG": "e xê gê", "MRI": "em a ai",
    "HIV": "hát i vê", "HBV": "hát bê vê", "HCV": "hát xê vê",
    # Computer Science
    "HTTPS": "ết ti ti pi ét", "NoSQL": "nâu ét kiu eo", "DevOps": "đép óp",
    "IoT": "ai ô ti", "macOS": "mác âu ét", "iOS": "ai âu ét",
    "IPv4": "ai pi vê bốn", "IPv6": "ai pi vê sáu", "UTF-8": "diu ti ép tám",
    "Node.js": "nốt giây ét", "HTTP/2": "ết ti ti pi hai",
    # History, Geography & Literature (Social Sciences)
    "TCN": "trước công nguyên", "SCN": "sau công nguyên",
    "tr.CN": "trước công nguyên", "s.CN": "sau công nguyên",
    "NXB": "nhà xuất bản", "LHQ": "liên hợp quốc", "ASEAN": "a xê an",
    "ĐBSCL": "đồng bằng sông cửu long", "ĐBSH": "đồng bằng sông hồng",
    "ĐNÁ": "đông nam á",
}

_NUM = r"-?\d+(?:[.,]\d+)?"
_COMP_ALT = "|".join(re.escape(k) for k in sorted(_COMPOUND_DOT_SUP_UNITS, key=len, reverse=True))
_UNIT_ALT = "|".join(re.escape(k) for k in sorted(_UNITS_CS, key=len, reverse=True))
_TERM_ALT = "|".join(re.escape(k) for k in sorted(_DOMAIN_TERMS, key=len, reverse=True))
_PLAIN_CHEM_ALT = "|".join(sorted(_PLAIN_CHEM, key=len, reverse=True))
_GREEK_ALT = "|".join(re.escape(k) for k in _GREEK)
_FRAC_ALT = "|".join(re.escape(k) for k in _FRACTIONS)
_MATH_ALT = "|".join(re.escape(k) for k in _MATH_SYMBOLS)

# Social sciences / typography / citation
_RE_CJK_BRACKETS = re.compile(r"[《》〈〉「」【】]")
_RE_VERSE_SLASH = re.compile(r"\s+/\s+")
_RE_AMPERSAND = re.compile(r"\s+&\s+")
_RE_SECTION = re.compile(r"§\s*(\d+)")
_RE_NUMERO = re.compile(r"№\s*(\d+)")
_RE_PAGE = re.compile(r"(?i)\btr\.\s*(\d+)")
_RE_TK = re.compile(r"\b(?:TK|tk\.)\s*(?=[IVXLC\d])")
_RE_MAP_SCALE = re.compile(r"(?<![\w.])1:(\d{1,3}(?:\.\d{3})+|\d{3,})(?!\d)")

# Geography DMS coordinates & bare DMS angles
_RE_COORD = re.compile(r"(?<![\w.])(\d{1,3})°(\d{1,2})[′'](?:(\d{1,2})[″\"])?\s*([BNĐTSEW])(?![\w\u0300-\u036f])")
_RE_COORD_DEG = re.compile(r"(?<![\w.])(\d{1,3})°\s*([BNĐTSEW])(?![\w\u0300-\u036f])")
_RE_DMS = re.compile(r"(?<![\w.])(\d{1,3})°(\d{1,2})[′'](?:(\d{1,2})[″\"])?")

# Computer Science notation
_RE_CS_LANG = re.compile(r"(?<![\w\u0300-\u036f])(C\+\+|C#|F#|\.NET)(?![\w\u0300-\u036f])")
_RE_HEX = re.compile(r"\b0[xX]([0-9A-Fa-f]{1,8})\b")
_RE_BIG_O = re.compile(r"(?<![\w\u0300-\u036f])O\(([^()]{1,24})\)")
_RE_CS_OP = re.compile(r"(?<=\S)\s*(!=|==|<=|>=|&&|\|\||=>|->)\s*(?=\S)")

# Chemistry hydrates, ions, formulas
_RE_HYDRATE = re.compile(
    r"((?:(?:[A-Z][a-z]?|\([A-Za-z₀-₉]+\))[₀-₉]*)+)\s*[·⋅]\s*(\d+)?\s*H₂O(?![A-Za-zÀ-ỹđ])"
)
_RE_ION = re.compile(
    r"(?<![A-Za-zÀ-ỹđ])((?:(?:[A-Z][a-z]?|\([A-Za-z₀-₉]+\))[₀-₉]*)+)([²³⁴⁵⁶⁷⁸⁹]?)([⁺⁻])(?![A-Za-zÀ-ỹđ])"
)
_RE_CHEM_FORMULA = re.compile(
    r"(?<![A-Za-zÀ-ỹđ])(?:(?:[A-Z][a-z]?|\([A-Za-z₀-₉]+\))[₀-₉]*)+(?:[₀-₉]+)(?:(?:[A-Z][a-z]?|\([A-Za-z₀-₉]+\))[₀-₉]*)*(?![A-Za-zÀ-ỹđ])"
)
_RE_PLAIN_CHEM = re.compile(rf"(?<![\w\u0300-\u036f])({_PLAIN_CHEM_ALT})(?![\w\u0300-\u036f])")
_RE_CHEM_PART = re.compile(r"\(([A-Za-z₀-₉]+)\)([₀-₉]*)|([A-Z][a-z]?)([₀-₉]*)")
_RE_VAR_SUB = re.compile(r"(?<![A-Za-zÀ-ỹđ])([A-Za-z])([₀-₉]+)(?![A-Za-zÀ-ỹđ])")
_RE_CHEM_ARROW = re.compile(r"\s*→\s*")
_RE_GAS_PPT = re.compile(r"([↑↓])")

# Units, temps, degrees, magnification, exponents
_RE_BP = re.compile(r"(?<![\w.])(\d{2,3})/(\d{2,3})\s*mmHg(?![\w\u0300-\u036f])")
_RE_TEMP_UNI = re.compile(rf"(?<![\w.])({_NUM})\s*([℃℉])")
_RE_TEMP = re.compile(rf"(?<![\w.])({_NUM})\s*°\s*([CF])(?![\w\u0300-\u036f])")
_RE_DEG = re.compile(rf"(?<![\w.])({_NUM})\s*°(?![\w\u0300-\u036f])")
_RE_COMP_UNIT = re.compile(rf"(?<![\w.])({_NUM})\s*({_COMP_ALT})(?![\w\u0300-\u036f/²³^])")
_RE_BARE_COMP_UNIT = re.compile(
    r"(?<![\w.])(" + "|".join(re.escape(k) for k in sorted(_COMPOUND_DOT_SUP_UNITS, key=len, reverse=True) if "·" in k or "⋅" in k or "⁻¹" in k or "⁻²" in k or "⁻³" in k) + r")(?![\w\u0300-\u036f])"
)
_RE_UNIT = re.compile(rf"(?<![\w.])({_NUM})\s*({_UNIT_ALT})(?![\w\u0300-\u036f/²³^])")
_RE_MAG = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)×(?!\s*\d)")
_RE_TERMS = re.compile(rf"(?<![\w\u0300-\u036f])({_TERM_ALT})(?![\w\u0300-\u036f])")
_RE_ASCII_POW = re.compile(r"(?<![\wÀ-ỹđ])([a-zA-Z]|\d+(?:[.,]\d+)?)\^(-?\d+|n)(?![\w\u0300-\u036f])")
_RE_SUP_NUM = re.compile(r"([⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+)")
_RE_SUP_N = re.compile(r"ⁿ")
_RE_VAR_POWER = re.compile(r"(?<![A-Za-zÀ-ỹđ])([a-zA-Z])(?=(?:[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+|ⁿ))")
_RE_DOT_MUL = re.compile(r"(?<=\S)\s*[·⋅]\s*(?=\S)")
_RE_GREEK = re.compile(rf"({_GREEK_ALT})")
_RE_FRAC = re.compile(rf"({_FRAC_ALT})")
_RE_MATH_SYM = re.compile(rf"({_MATH_ALT})")
_RE_MATH_OP = re.compile(r"(?<=\S)\s*([+=<>])\s*(?=\S)")
_RE_ASCII_VAR_OP = re.compile(
    r"(?<![A-Za-zÀ-ỹđ])([a-zA-Z])(?=\s+(?:cộng|trừ|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn|xấp xỉ|thuộc|vuông góc|song song|suy ra|tiến tới|tương đương|tỉ lệ|giao|hợp|và|hoặc))"
)
_RE_OP_ASCII_VAR = re.compile(
    r"(\b(?:cộng|trừ|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn|xấp xỉ|của|tiến tới|suy ra|tương đương|giao|hợp|phủ định|thuận với)\s+)([a-zA-Z])(?![A-Za-zÀ-ỹđ])"
)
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


def _expand_power_text(raw: str) -> str:
    if raw == "2":
        return " bình phương "
    if raw == "3":
        return " lập phương "
    if raw == "n":
        return " mũ en "
    if raw.startswith("-"):
        return f" mũ âm {raw[1:]} "
    if raw.startswith("+"):
        return f" mũ dương {raw[1:]} "
    return f" mũ {raw} "


def _expand_sup(m: re.Match[str]) -> str:
    return _expand_power_text(m[1].translate(_SUP_DIGITS))


def _expand_big_o(m: re.Match[str]) -> str:
    inner = m[1].strip()
    inner = re.sub(r"\blog\b", "lốc", inner)
    inner = re.sub(r"\b([a-zA-Z])\b", lambda x: _VI_LETTER[x[1].lower()], inner)
    return f" ô lớn của {inner} "


def normalize_stem(text: str) -> str:
    """Expand Math, Physics, Chemistry, Biology, CS and Social Science notation."""
    has_chem = bool(_RE_CHEM_FORMULA.search(text) or _RE_ION.search(text)) or ("⇌" in text) or ("⇄" in text)

    # 1. Social sciences typography, citations, map scale, history/geography coordinates.
    text = _RE_CJK_BRACKETS.sub("", text)
    text = _RE_VERSE_SLASH.sub(", ", text)
    text = _RE_AMPERSAND.sub(" và ", text)
    text = _RE_SECTION.sub(r"mục \1", text)
    text = _RE_NUMERO.sub(r"số \1", text)
    text = _RE_PAGE.sub(r"trang \1", text)
    text = _RE_TK.sub("thế kỷ ", text)
    text = _RE_MAP_SCALE.sub(r"1 chia \1", text)
    text = _RE_COORD.sub(
        lambda m: f"{int(m[1])} độ {int(m[2])} phút" + (f" {int(m[3])} giây" if m[3] else "") + f" {_COMPASS[m[4]]}",
        text,
    )
    text = _RE_COORD_DEG.sub(lambda m: f"{int(m[1])} độ {_COMPASS[m[2]]}", text)
    text = _RE_DMS.sub(
        lambda m: f"{int(m[1])} độ {int(m[2])} phút" + (f" {int(m[3])} giây" if m[3] else ""),
        text,
    )

    # 2. Computer Science tokens & multi-char operators.
    cs_map = {"C++": "xê cộng cộng", "C#": "xê thăng", "F#": "ép thăng", ".NET": "đót nét"}
    text = _RE_CS_LANG.sub(lambda m: f" {cs_map[m[1]]} ", text)
    text = _RE_HEX.sub(
        lambda m: "không ích " + " ".join(_VI_LETTER[c] if c.isalpha() else c for c in m[1].lower()),
        text,
    )
    text = _RE_BIG_O.sub(_expand_big_o, text)
    cs_op_map = {
        "!=": " khác ", "==": " bằng ", "<=": " nhỏ hơn hoặc bằng ", ">=": " lớn hơn hoặc bằng ",
        "&&": " và ", "||": " hoặc ", "=>": " suy ra ", "->": " trỏ tới ",
    }
    text = _RE_CS_OP.sub(lambda m: cs_op_map[m[1]], text)

    # 3. Units with dots/exponents, blood pressure, temperatures, degrees, magnification.
    text = _RE_BP.sub(r"\1 trên \2 mi li mét thủy ngân", text)
    text = _RE_TEMP_UNI.sub(lambda m: f"{m[1]} độ {'xê' if m[2] == '℃' else 'ép'}", text)
    text = _RE_TEMP.sub(lambda m: f"{m[1]} độ {'xê' if m[2] == 'C' else 'ép'}", text)
    text = _RE_DEG.sub(r"\1 độ", text)
    text = _RE_COMP_UNIT.sub(lambda m: f"{m[1]} {_COMPOUND_DOT_SUP_UNITS[m[2]]}", text)
    text = _RE_BARE_COMP_UNIT.sub(lambda m: f" {_COMPOUND_DOT_SUP_UNITS[m[1]]} ", text)
    text = _RE_MAG.sub(r"\1 lần", text)

    # 4. Chemistry hydrates, ions, subscript formulas and unambiguous plain formulas.
    text = _RE_HYDRATE.sub(
        lambda m: f" {_spell_chem_group(m[1])} ngậm " + (f"{m[2]} " if m[2] else "") + "hát hai ô ",
        text,
    )
    text = _RE_ION.sub(
        lambda m: f" {_spell_chem_group(m[1])} "
        + (f"{m[2].translate(_SUP_CHARGE_NUM)} " if m[2] else "")
        + ("cộng " if m[3] == "⁺" else "trừ "),
        text,
    )
    text = _RE_CHEM_FORMULA.sub(lambda m: f" {_spell_chem_group(m[0])} ", text)
    text = _RE_PLAIN_CHEM.sub(lambda m: f" {_spell_chem_group(m[1])} ", text)
    text = _RE_VAR_SUB.sub(
        lambda m: f" {_VI_LETTER[m[1].lower()]} {m[2].translate(_SUB_DIGITS)} ",
        text,
    )
    if "→" in text:
        arrow_word = " tạo thành " if has_chem else (" tiến tới " if "∞" in text else " suy ra ")
        text = _RE_CHEM_ARROW.sub(arrow_word, text)
    text = _RE_GAS_PPT.sub(lambda m: " bay hơi " if m[1] == "↑" else " kết tủa ", text)

    # 5. Domain standard terms (Biology, Chemistry, CS, History, Geography, Literature).
    text = _RE_TERMS.sub(lambda m: f" {_DOMAIN_TERMS[m[1]]} ", text)

    # 6. ASCII ^ powers and Unicode exponents, then remaining SI/medical/CS units.
    text = _RE_ASCII_POW.sub(
        lambda m: (_VI_LETTER[m[1].lower()] if m[1].isalpha() else m[1]) + _expand_power_text(m[2]),
        text,
    )
    text = _RE_VAR_POWER.sub(lambda m: f"{_VI_LETTER[m[1].lower()]}", text)
    text = _RE_SUP_NUM.sub(_expand_sup, text)
    text = _RE_SUP_N.sub(" mũ en ", text)
    text = _RE_UNIT.sub(lambda m: f"{m[1]} {_UNITS_CS[m[2]]}", text)

    # 7. Centered-dot multiplication, Greek letters, Unicode fractions and math operators.
    text = _RE_DOT_MUL.sub(" nhân ", text)
    text = _RE_GREEK.sub(lambda m: f" {_GREEK[m[1]]} ", text)
    text = _RE_FRAC.sub(lambda m: f" {_FRACTIONS[m[1]]} ", text)
    text = _RE_MATH_SYM.sub(lambda m: f" {_MATH_SYMBOLS[m[1]]} ", text)
    text = _RE_MATH_OP.sub(
        lambda m: {"+": " cộng ", "=": " bằng ", "<": " nhỏ hơn ", ">": " lớn hơn "}[m[1]],
        text,
    )
    text = _RE_ASCII_VAR_OP.sub(lambda m: _VI_LETTER[m[1].lower()], text)
    text = _RE_OP_ASCII_VAR.sub(lambda m: f"{m[1]}{_VI_LETTER[m[2].lower()]}", text)

    return _RE_MULTI_SPACE.sub(" ", text)

