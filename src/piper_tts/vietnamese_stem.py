"""Vietnamese spoken normalization for STEM, CS, Social Sciences, Finance, Admin, Engineering, Digital & Music."""

import re

# Vietnamese letter readings used in formulas, codes and acronyms.
_VI_LETTER = {
    "a": "a", "b": "bê", "c": "xê", "d": "đê", "e": "e", "f": "ép", "g": "gờ",
    "h": "hát", "i": "i", "j": "gi", "k": "ca", "l": "lờ", "m": "mờ", "n": "en",
    "o": "ô", "p": "pê", "q": "quy", "r": "rờ", "s": "ét", "t": "tê", "u": "u",
    "v": "vê", "w": "vê kép", "x": "ích", "y": "i", "z": "dét",
}

_SUB_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUB_CHARS = frozenset("₀₁₂₃₄₅₆₇₈₉")
_SUP_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_SUP_CHARGE_NUM = str.maketrans("²³⁴⁵⁶⁷⁸⁹", "23456789")
_CS_LANG_MAP = {"C++": "xê cộng cộng", "C#": "xê thăng", "F#": "ép thăng", ".NET": "đót nét"}
_CS_OP_MAP = {
    "!=": " khác ", "==": " bằng ", "<=": " nhỏ hơn hoặc bằng ", ">=": " lớn hơn hoặc bằng ",
    "&&": " và ", "||": " hoặc ", "=>": " suy ra ", "->": " trỏ tới ",
}
_MATH_ASCII_OP_MAP = {"+": " cộng ", "=": " bằng ", "<": " nhỏ hơn ", ">": " lớn hơn "}
_COMPASS = {
    "B": "bắc", "N": "nam", "Đ": "đông", "T": "tây",
    "E": "đông", "W": "tây", "S": "nam",
}
_PREFIX_CURRENCY = {
    "$": "đô la", "€": "ơ rô", "£": "bảng anh",
    "¥": "yên nhật", "₩": "uôn", "฿": "bạt thái",
}
_SUFFIX_CURRENCY = {
    "vnđ": "đồng", "vnd": "đồng", "đ": "đồng", "₫": "đồng",
    "$": "đô la", "€": "ơ rô", "£": "bảng anh", "¥": "yên nhật", "₩": "uôn", "฿": "bạt thái",
    "usd": "đô la", "eur": "ơ rô", "gbp": "bảng anh", "jpy": "yên nhật",
    "krw": "uôn", "cny": "nhân dân tệ", "ndt": "nhân dân tệ",
    "thb": "bạt thái", "aud": "đô la úc", "sgd": "đô la sinh ga po",
}
_TLD_READ = {
    "vn": "vê en", "com": "com", "net": "nét", "org": "o rờ gờ",
    "edu": "e đu", "gov": "gờ ô vê", "io": "ai ô", "ai": "ây ai", "dev": "đép",
}
_LATEX_CMDS = {
    "times": "nhân", "cdot": "nhân", "div": "chia",
    "pm": "cộng trừ", "mp": "trừ cộng",
    "approx": "xấp xỉ", "neq": "khác", "ne": "khác",
    "leq": "nhỏ hơn hoặc bằng", "le": "nhỏ hơn hoặc bằng",
    "geq": "lớn hơn hoặc bằng", "ge": "lớn hơn hoặc bằng",
    "equiv": "tương đương", "propto": "tỉ lệ thuận với", "infty": "vô cực",
    "sum": "tổng", "prod": "tích", "int": "tích phân",
    "partial": "đạo hàm riêng", "nabla": "na bờ la",
    "in": "thuộc", "notin": "không thuộc",
    "subset": "là tập con của", "subseteq": "là tập con của",
    "cup": "hợp", "cap": "giao", "emptyset": "tập rỗng",
    "forall": "với mọi", "exists": "tồn tại",
    "Rightarrow": "suy ra", "Leftrightarrow": "tương đương",
    "rightarrow": "suy ra", "to": "suy ra",
    "perp": "vuông góc với", "parallel": "song song với",
    "angle": "góc", "degree": "độ", "circ": "độ",
    "land": "và", "lor": "hoặc", "neg": "phủ định",
    "therefore": "suy ra", "because": "vì",
    "sin": "sin", "cos": "cốt", "tan": "tang", "cot": "cô tang",
    "log": "lốc", "ln": "lốc tự nhiên", "lim": "giới hạn",
    "alpha": "an pha", "beta": "bê ta", "gamma": "gam ma", "delta": "đen ta",
    "Delta": "đen ta", "epsilon": "ép xi lon", "varepsilon": "ép xi lon",
    "zeta": "dê ta", "eta": "ê ta", "theta": "thê ta", "vartheta": "thê ta",
    "iota": "i ô ta", "kappa": "cáp pa", "lambda": "lam đa", "Lambda": "lam đa",
    "mu": "mi uy", "nu": "nuy", "xi": "xi", "pi": "pi", "Pi": "pi",
    "rho": "rô", "sigma": "xích ma", "Sigma": "xích ma", "tau": "tau",
    "upsilon": "úp xi lon", "phi": "phi", "varphi": "phi", "Phi": "phi",
    "chi": "khi", "psi": "pờ xi", "Psi": "pờ xi", "omega": "ô mê ga", "Omega": "ô mê ga",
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
    "♯": "thăng", "♭": "giáng", "♮": "bình",
}

# Compound units with dots or exponents (matched before generic dot/exponent rules).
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
    "m³/h": "mét khối trên giờ", "m^3/h": "mét khối trên giờ",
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
    # Kinematics, automotive, construction & compound SI
    "L/100km": "lít trên một trăm ki lô mét", "l/100km": "lít trên một trăm ki lô mét",
    "km/L": "ki lô mét trên lít", "km/l": "ki lô mét trên lít",
    "km/h": "ki lô mét trên giờ", "mm/h": "mi li mét trên giờ",
    "m/s": "mét trên giây", "cm/s": "xăng ti mét trên giây", "mm/s": "mi li mét trên giây",
    "rad/s": "ra đi an trên giây", "rpm": "vòng trên phút",
    "J/kg": "giun trên ki lô gam", "V/m": "vôn trên mét", "A/m": "am pe trên mét",
    "ha": "héc ta", "tấn/ha": "tấn trên héc ta", "tạ/ha": "tạ trên héc ta",
    "mm/năm": "mi li mét trên năm",
    "Nm": "niu tơn mét", "cc": "xê xê", "HP": "mã lực", "hp": "mã lực",
    "kVA": "ki lô vôn am pe", "VA": "vôn am pe", "BTU": "bê tê u",
    "dBm": "đê xi ben em", "dBA": "đê xi ben a",
    # Imperial / US customary units
    "inches": "in", "inch": "in", "ft": "phít", "yd": "dát", "miles": "dặm", "mile": "dặm",
    "lbs": "pao", "lb": "pao", "oz": "ao xơ", "gal": "ga lông",
    "psi": "pi ét ai", "mph": "dặm trên giờ", "nmi": "hải lý", "kt": "hải lý trên giờ",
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

# Case-sensitive domain terms across STEM, CS, Finance, Admin, Law & Social Sciences.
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
    # Computer Science & Digital
    "HTTPS": "ết ti ti pi ét", "NoSQL": "nâu ét kiu eo", "DevOps": "đép óp",
    "IoT": "ai ô ti", "macOS": "mác âu ét", "iOS": "ai âu ét",
    "IPv4": "ai pi vê bốn", "IPv6": "ai pi vê sáu", "UTF-8": "diu ti ép tám",
    "Node.js": "nốt giây ét", "HTTP/2": "ết ti ti pi hai",
    # Finance, Economics & Commerce
    "VN-Index": "vê en in đếch", "EBITDA": "e bít đa",
    "P/E": "pê trên e", "P/B": "pê trên bê",
    "GDP": "gi đi pi", "GNP": "gi en pi", "CPI": "xi pi ai",
    "FDI": "ép đi ai", "ODA": "ô đi ây", "VAT": "vê a tê",
    "IPO": "ai pi ô", "ROI": "rờ ô i", "ROE": "rờ ô e", "ROA": "rờ ô a",
    "KPI": "cây pi ai", "EPS": "e pê ét",
    "TNHH": "trách nhiệm hữu hạn", "CTCP": "công ty cổ phần",
    # Vietnamese Administration, Law & Education
    "UBND": "ủy ban nhân dân", "HĐND": "hội đồng nhân dân", "MTTQ": "mặt trận tổ quốc",
    "BHXH": "bảo hiểm xã hội", "BHYT": "bảo hiểm y tế", "BHTN": "bảo hiểm thất nghiệp",
    "THPT": "trung học phổ thông", "THCS": "trung học cơ sở",
    "SĐT": "số điện thoại", "STK": "số tài khoản", "CMND": "chứng minh nhân dân",
    "GPLX": "giấy phép lái xe", "GCNQSDĐ": "giấy chứng nhận quyền sử dụng đất",
    "NĐ-CP": "nghị định chính phủ", "QĐ-TTg": "quyết định thủ tướng",
    "TT-BTC": "thông tư bộ tài chính", "TT-BYT": "thông tư bộ y tế",
    "TT-BGDĐT": "thông tư bộ giáo dục và đào tạo", "TT-BGTVT": "thông tư bộ giao thông vận tải",
    # History, Geography & Literature (Social Sciences)
    "TCN": "trước công nguyên", "SCN": "sau công nguyên",
    "tr.CN": "trước công nguyên", "s.CN": "sau công nguyên",
    "NXB": "nhà xuất bản", "LHQ": "liên hợp quốc", "ASEAN": "a xê an",
    "ĐBSCL": "đồng bằng sông cửu long", "ĐBSH": "đồng bằng sông hồng",
    "ĐNÁ": "đông nam á",
}

_ADMIN_ABBREV = [
    (re.compile(r"\b(?:TP\.\s*HCM|TPHCM)\b"), "thành phố hồ chí minh"),
    (re.compile(r"\bTP\.\s*(?=[A-ZÀ-ỸĐ])"), "thành phố "),
    (re.compile(r"\bTX\.\s*(?=[A-ZÀ-ỸĐ])"), "thị xã "),
    (re.compile(r"\bTT\.\s*(?=[A-ZÀ-ỸĐ])"), "thị trấn "),
    (re.compile(r"\bPGS\.\s*TS\.?"), "phó giáo sư tiến sĩ"),
    (re.compile(r"\bGS\.\s*TS\.?"), "giáo sư tiến sĩ"),
    (re.compile(r"\bPGS\.\s*(?=[A-ZÀ-ỸĐ])"), "phó giáo sư "),
    (re.compile(r"\bGS\.\s*(?=[A-ZÀ-ỸĐ])"), "giáo sư "),
    (re.compile(r"\bThS\.\s*(?=[A-ZÀ-ỸĐ])"), "thạc sĩ "),
    (re.compile(r"\bTS\.\s*(?=[A-ZÀ-ỸĐ])"), "tiến sĩ "),
    (re.compile(r"\bBS\.\s*(?=[A-ZÀ-ỸĐ])"), "bác sĩ "),
    (re.compile(r"\bDS\.\s*(?=[A-ZÀ-ỸĐ])"), "dược sĩ "),
    (re.compile(r"\bKS\.\s*(?=[A-ZÀ-ỸĐ])"), "kỹ sư "),
    (re.compile(r"\bLS\.\s*(?=[A-ZÀ-ỸĐ])"), "luật sư "),
    (re.compile(r"\bKTS\.\s*(?=[A-ZÀ-ỸĐ])"), "kiến trúc sư "),
    (re.compile(r"\bĐH\s+(?=[A-ZÀ-ỸĐ])"), "đại học "),
    (re.compile(r"\bCĐ\s+(?=[A-ZÀ-ỸĐ])"), "cao đẳng "),
    (re.compile(r"\bQ\.\s*(\d+)\b"), r"quận \1"),
    (re.compile(r"\bP\.\s*(\d+)\b"), r"phường \1"),
    (re.compile(r"\bQH(\d{1,2})\b"), r"quốc hội khóa \1"),
]

_NUM = r"-?\d+(?:[.,]\d+)?"
_GROUPED_NUM = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?"
_RE_COMMA_THOUS = re.compile(r"\d{1,3}(?:,\d{3})+")
_COMP_ALT = "|".join(re.escape(k) for k in sorted(_COMPOUND_DOT_SUP_UNITS, key=len, reverse=True))
_UNIT_ALT = "|".join(re.escape(k) for k in sorted(_UNITS_CS, key=len, reverse=True))
_TERM_ALT = "|".join(re.escape(k) for k in sorted(_DOMAIN_TERMS, key=len, reverse=True))
_PLAIN_CHEM_ALT = "|".join(sorted(_PLAIN_CHEM, key=len, reverse=True))
_GREEK_ALT = "|".join(re.escape(k) for k in _GREEK)
_FRAC_ALT = "|".join(re.escape(k) for k in _FRACTIONS)
_MATH_ALT = "|".join(re.escape(k) for k in _MATH_SYMBOLS)
_SUF_CUR_ALT = "|".join(re.escape(k) for k in sorted(_SUFFIX_CURRENCY, key=len, reverse=True))

# Typography, music notes, citations, legal doc numbers
_RE_DECORATIVE = re.compile(r"[《》〈〉「」【】♩♪♫♬]")
_RE_MD_HEADING = re.compile(r"(?m)^\s*#{1,6}\s+")
_RE_MD_QUOTE = re.compile(r"(?m)^\s*>\s+")
_RE_MD_TABLE_SEP = re.compile(r"(?m)^[ \t]{0,8}\|(?:[ \t]{0,8}:?-{3,20}:?[ \t]{0,8}\|)+[ \t]{0,8}$")
_RE_MD_TABLE_PIPE = re.compile(r"[ \t]{0,8}\|[ \t]{0,8}")
_RE_MD_BULLET = re.compile(r"(?m)^\s*[-*•]\s+")
_RE_MD_LINK = re.compile(r"\[([^\[\]]{1,200})\]\(https?://[^)\s]{1,500}\)")
_RE_URL = re.compile(
    r"(?:https?://(?:www\.)?|(?<![\w.])www\.)([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,5})(?::\d{1,5})?(?:/[^\s<>)\"']{0,500})?"
)
_RE_MD_CODE = re.compile(r"`([^`\n]{1,200})`")
_RE_MD_BOLD = re.compile(r"\*\*([^*\n]{1,200})\*\*")
_RE_MD_STRIKE = re.compile(r"~~([^~\n]{1,200})~~")
_RE_MD_ITALIC = re.compile(r"(?<!\w)\*([^*\s][^*\n]{0,198}?)\*(?!\w)")
_RE_LATEX_DOLLAR = re.compile(r"\$\$?([^$\n]{0,200}(?:\\|\^\{)[^$\n]{0,200})\$\$?")
_RE_LATEX_DELIM = re.compile(r"\\[\(\)\[\]]")
_RE_LATEX_TEXT = re.compile(r"\\(?:text|mathrm|mathbf|mathit)\{([^{}]{1,80})\}")
_RE_LATEX_DEG = re.compile(r"\^\s*\{?\s*\\(?:circ|degree)\s*\}?")
_RE_LATEX_POW = re.compile(r"\^\{(-?\d{1,6}|n)\}")
_RE_LATEX_SQRT_N = re.compile(r"\\sqrt\[([34])\]\{([^{}]{1,64})\}")
_RE_LATEX_SQRT = re.compile(r"\\sqrt\{([^{}]{1,64})\}")
_RE_LATEX_FRAC = re.compile(r"\\frac\{([^{}]{1,64})\}\{([^{}]{1,64})\}")
_LATEX_ALT = "|".join(sorted(_LATEX_CMDS, key=len, reverse=True))
_RE_LATEX_CMD = re.compile(rf"\\({_LATEX_ALT})(?![A-Za-z])")
_RE_LATEX_ESC = re.compile(r"\\([%&])")
_RE_VERSE_SLASH = re.compile(r"[ \t]{1,8}/[ \t]{1,8}")
_RE_AMPERSAND = re.compile(r"[ \t]{1,8}&[ \t]{1,8}")
_RE_SECTION = re.compile(r"§\s*(\d+)")
_RE_NUMERO = re.compile(r"№\s*(\d+)")
_RE_PAGE = re.compile(r"(?i)\btr\.\s*(\d+)")
_RE_TK = re.compile(r"\b(?:TK|tk\.)\s*(?=[IVXLC\d])")
_RE_LEGAL_DOC = re.compile(r"\b(\d+)/(\d{4})/(NĐ-CP|QĐ-TTg|TT-BTC|TT-BYT|TT-BGDĐT|TT-BGTVT)\b")
_RE_MAP_SCALE = re.compile(r"(?<![\w.])1:(\d{1,3}(?:\.\d{3})+|\d{3,})(?!\d)")

# Digital life: email, intl phone, versions, aspect ratios, 24/7, 5G/4K/3D, chip codes
_RE_EMAIL = re.compile(r"(?<![A-Za-z0-9._-])([A-Za-z0-9._-]{1,64})@([A-Za-z0-9-]{1,63}(?:\.[A-Za-z]{2,16}){1,6})\b")
_RE_INTL_PHONE = re.compile(r"\+(\d{1,3})((?:[\s.-]\d{2,4}){2,3})\b")
_RE_VER_V = re.compile(r"(?i)\b(?:(?:phiên\s+)?bản\s+)?v(\d+(?:\.\d+)+)\b")
_RE_VER_BARE = re.compile(r"(?<![\w.])(\d{1,2}(?:\.\d{1,2}){2,})(?![\w])")
_RE_ASPECT_CTX = re.compile(r"(?i)(\b(?:tỉ\s+lệ|tỷ\s+lệ|màn\s+hình|khung\s+hình)\s+)(\d{1,2}):(\d{1,2})\b")
_RE_ASPECT_BARE = re.compile(r"(?<![\w:])(16:9|21:9|4:3|3:2|1:1)(?![\w:])")
_RE_ASPECT_CHAIN = re.compile(r"(?i)(chia\s+\d{1,2}\s+(?:và|hoặc|hay)\s+)(\d{1,2}):(\d{1,2})\b")
_RE_24_7 = re.compile(r"\b24/7\b")
_RE_TECH_GEN = re.compile(r"(?<![\w\u0300-\u036f])([2-6])G(?![\w\u0300-\u036f])")
_RE_TECH_RES = re.compile(r"(?<![\w\u0300-\u036f])([248])K(?![\w\u0300-\u036f])")
_RE_TECH_DIM = re.compile(r"(?<![\w\u0300-\u036f])([234])D(?![\w\u0300-\u036f])")
_RE_DIAMETER = re.compile(r"Ø\s*(\d+(?:[.,]\d+)?)")
_SOLFEGE = {"do": "đô", "re": "rê", "mi": "mi", "fa": "pha", "sol": "son", "la": "la", "si": "si"}
_RE_SOLFEGE_ACC = re.compile(r"(?i)(?<![A-Za-zÀ-ỹđ])(do|re|mi|fa|sol|la|si)([♯♭♮])")
_RE_NOTE_ACC = re.compile(r"(?<![A-Za-zÀ-ỹđ])([A-G])([♯♭♮])")
_VI_LABEL_WORDS = (
    r"quốc\s+lộ|tỉnh\s+lộ|khu\s+phố|chung\s+cư|căn\s+hộ|lớp|phòng|tầng|lầu|"
    r"khu|tòa|số|nhà|đường|phố|cổng|cửa|lô|ghế|bàn|dãy|hạng|loại|nhóm|tổ|đội|"
    r"câu|bài|đề|mã|hẻm|ngõ|ngách|khối"
)
_RE_VI_LABEL = re.compile(
    rf"(?i)\b({_VI_LABEL_WORDS})(\s+)(\d{{1,4}})\s*([A-Z])(?![\w\u0300-\u036f])"
)
_RE_VI_LABEL_CHAIN = re.compile(
    rf"(?i)(\b(?:{_VI_LABEL_WORDS})\s+(?:\d{{1,4}}\s+[a-zà-ỹđ]+(?:,\s*|\s+(?:và|hoặc|hay)\s+))+)(\d{{1,4}})\s*([A-Z])(?![\w\u0300-\u036f])"
)
_RE_ASCII_SUB_VAR = re.compile(r"(?<![A-Za-zÀ-ỹđ])([a-zA-Z])\s+-\s+([a-zA-Z])(?![A-Za-zÀ-ỹđ])")
_RE_ASCII_SUB_NUM = re.compile(r"(?<=\d)\s+-\s+(?=\d)")
_RE_UNARY_NEG_VAR = re.compile(
    r"(?<![A-Za-zÀ-ỹđ\d])-([a-zA-Z])(?=\s+(?:cộng|trừ|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn))"
)

# Fast-path pre-checks so plain Vietnamese prose skips STEM/unit regexes.
_RE_HAS_DIGIT = re.compile(r"[0-9¹²³⁰-⁹₀-₉]")
_STEM_TRIGGER_CHARS = "".join(
    dict.fromkeys(
        "".join(_PREFIX_CURRENCY)
        + "".join(_GREEK)
        + "".join(_FRACTIONS)
        + "".join(_MATH_SYMBOLS)
        + "°℃℉♩♪♫♬Ø§№&/@^+=<>·⋅→↑↓#|\\`*-•~[《》〈〉「」【】¹²³⁰⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉⁺⁻ⁿ"
    )
)
_RE_HAS_STEM_CHAR = re.compile(
    "[" + re.escape(_STEM_TRIGGER_CHARS) + "]"
)
_RE_HAS_UPPER_CODE = re.compile(
    r"[A-ZÀ-ỸĐ]{2,}|[a-z][A-Z]|[A-Z]/[A-Z]|[A-ZÀ-ỸĐ][a-z]?\.(?:\s|\d)|\b(?:Node\.js|www\.|tk\.|tr\.\s*\d|O\()"
)

# Finance: prefix/suffix currencies & colloquial Vietnamese money (50k, 15tr, 2tr5)
_RE_PRE_CUR = re.compile(rf"([$€£¥₩฿])\s*({_GROUPED_NUM})(?![\w\u0300-\u036f])")
_RE_SUF_CUR = re.compile(rf"(?<![\w.])({_GROUPED_NUM})[ \t]*({_SUF_CUR_ALT})(?![\w\u0300-\u036f\\])", re.IGNORECASE)
_RE_SHORTHAND_TR_HALF = re.compile(r"(?<![\w.])(\d+)tr([1-9])(?![\w\u0300-\u036f])", re.IGNORECASE)
_RE_SHORTHAND_TR = re.compile(r"(?<![\w.])(\d+(?:,\d+)?)tr(?![\w\u0300-\u036f])", re.IGNORECASE)
_RE_SHORTHAND_K = re.compile(r"(?<![\w.])(\d+(?:,\d+)?)k(?![\w\u0300-\u036f])")

# Geography DMS coordinates & bare DMS angles
_RE_COORD = re.compile(r"(?<![\w.])(\d{1,3})°(\d{1,2})[′'](?:(\d{1,2})[″\"])?\s*([BNĐTSEW])(?![\w\u0300-\u036f])")
_RE_COORD_DEG = re.compile(r"(?<![\w.])(\d{1,3})°\s*([BNĐTSEW])(?![\w\u0300-\u036f])")
_RE_DMS = re.compile(r"(?<![\w.])(\d{1,3})°(\d{1,2})[′'](?:(\d{1,2})[″\"])?")

# Computer Science notation
_RE_CS_LANG = re.compile(r"(?<![\w\u0300-\u036f])(C\+\+|C#|F#|\.NET)(?![\w\u0300-\u036f])")
_RE_HEX = re.compile(r"\b0[xX]([0-9A-Fa-f]{1,8})\b")
_RE_BIG_O = re.compile(r"(?<![\w\u0300-\u036f])O\(([^()]{1,24})\)")
_RE_CS_OP = re.compile(r"(?<=\S)\s*(!=|==|<=|>=|&&|\|\||=>|->)\s*(?=\S)")

# Chemistry hydrates, ions, formulas (bounded, linear-time to prevent ReDoS)
_CHEM_UNIT = r"(?:(?:[A-Z][a-z]?|\([A-Z][A-Za-z₀-₉]{0,12}\))[₀-₉]{0,2})"
_RE_HYDRATE = re.compile(
    rf"(?<![A-Za-zÀ-ỹđ₀-₉])({_CHEM_UNIT}{{1,12}})\s*[·⋅]\s*(\d{{1,2}})?\s*H₂O(?![A-Za-zÀ-ỹđ])"
)
_RE_ION = re.compile(
    rf"(?<![A-Za-zÀ-ỹđ₀-₉])({_CHEM_UNIT}{{1,12}})([²³⁴⁵⁶⁷⁸⁹]?)([⁺⁻])(?![A-Za-zÀ-ỹđ])"
)
_RE_CHEM_FORMULA = re.compile(
    rf"(?<![A-Za-zÀ-ỹđ₀-₉])({_CHEM_UNIT}{{1,16}})(?![A-Za-zÀ-ỹđ₀-₉])"
)
_RE_BIG_O_LOG = re.compile(r"\blog\b")
_RE_BIG_O_VAR = re.compile(r"\b([a-zA-Z])\b")
_RE_PHONE_SEP = re.compile(r"[\s.-]+")
_RE_PLAIN_CHEM = re.compile(rf"(?<![\w\u0300-\u036f])({_PLAIN_CHEM_ALT})(?![\w\u0300-\u036f])")
_RE_CHEM_PART = re.compile(r"\(([A-Z][A-Za-z₀-₉]*)\)([₀-₉]*)|([A-Z][a-z]?)([₀-₉]*)")
_RE_VAR_SUB = re.compile(r"(?<![A-Za-zÀ-ỹđ])([A-Za-z])([₀-₉]+)(?![A-Za-zÀ-ỹđ])")
_RE_ANY_SUB = re.compile(r"([₀-₉]+)")
_RE_CHEM_ARROW = re.compile(r"[ \t]{0,8}→[ \t]{0,8}")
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
_RE_CODE_ALNUM = re.compile(r"(?<![\w\u0300-\u036f])([A-Z])(\d{1,2})(?![\w\u0300-\u036f])")
_RE_DOT_MUL = re.compile(r"(?<=\S)\s*[·⋅]\s*(?=\S)")
_RE_GREEK = re.compile(rf"({_GREEK_ALT})")
_RE_FRAC = re.compile(rf"({_FRAC_ALT})")
_RE_MATH_SYM = re.compile(rf"({_MATH_ALT})")
_RE_MATH_OP = re.compile(r"(?<=\S)[ \t]*([+=<>])[ \t]*(?=\S)")
_RE_ASCII_VAR_OP = re.compile(
    r"(?<![A-Za-z0-9À-ỹđ])([a-zA-Z])(?=\s+(?:cộng|trừ|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn|xấp xỉ|thuộc|vuông góc|song song|suy ra|tiến tới|tương đương|tỉ lệ|giao|hợp|và|hoặc))"
)
_RE_OP_ASCII_VAR = re.compile(
    r"(\b(?:cộng|trừ|nhân|chia|bằng|khác|nhỏ hơn|lớn hơn|xấp xỉ|của|tiến tới|suy ra|tương đương|giao|hợp|phủ định|thuận với)\s+)([a-zA-Z])(?![A-Za-zÀ-ỹđ])"
)
_RE_LATEX_FN_ARG = re.compile(r"\\(sin|cos|tan|cot|log|ln)\s*\(\s*([a-zA-Z])\s*\)")
_RE_MULTI_SPACE = re.compile(r" {2,}")
_DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()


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
    inner = _RE_BIG_O_LOG.sub("lốc", inner)
    inner = _RE_BIG_O_VAR.sub(lambda x: _VI_LETTER[x[1].lower()], inner)
    return f" ô lớn của {inner} "


def _expand_email(m: re.Match[str]) -> str:
    user = m[1].replace(".", " chấm ").replace("_", " gạch dưới ").replace("-", " gạch ngang ")
    parts = m[2].split(".")
    dom = " chấm ".join(_TLD_READ.get(p.lower(), p) for p in parts)
    return f"{user} a còng {dom}"


def _expand_url(m: re.Match[str]) -> str:
    raw = m[0]
    trail = ""
    while raw and raw[-1] in ".,;:!?":
        trail = raw[-1] + trail
        raw = raw[:-1]
    domain = m[1].rstrip(".,;:!?")
    spoken = " chấm ".join(_TLD_READ.get(p.lower(), p) for p in domain.split("."))
    return f"liên kết {spoken}{trail}"


def _expand_latex(text: str) -> str:
    def _var(s: str) -> str:
        s = s.strip()
        return _VI_LETTER[s.lower()] if len(s) == 1 and s.isascii() and s.isalpha() else s

    text = _RE_LATEX_DOLLAR.sub(r" \1 ", text)
    text = _RE_LATEX_DELIM.sub(" ", text)
    text = _RE_LATEX_TEXT.sub(r"\1", text)
    text = _RE_LATEX_DEG.sub(" độ ", text)
    text = _RE_LATEX_POW.sub(r"^\1", text)
    text = _RE_LATEX_FN_ARG.sub(lambda m: f" {_LATEX_CMDS[m[1]]} {_VI_LETTER[m[2].lower()]} ", text)
    text = _RE_LATEX_SQRT_N.sub(
        lambda m: f" căn bậc {'ba' if m[1] == '3' else 'bốn'} của {_var(m[2])} ", text
    )
    text = _RE_LATEX_SQRT.sub(lambda m: f" căn bậc hai của {_var(m[1])} ", text)
    text = _RE_LATEX_FRAC.sub(lambda m: f" {_var(m[1])} phần {_var(m[2])} ", text)
    text = _RE_LATEX_CMD.sub(lambda m: f" {_LATEX_CMDS[m[1]]} ", text)
    text = _RE_LATEX_ESC.sub(lambda m: " và " if m[1] == "&" else "%", text)
    return text


def normalize_stem(text: str) -> str:
    """Expand closed domain notations into Vietnamese before number/syllable encoding."""
    has_digit = bool(_RE_HAS_DIGIT.search(text))
    has_stem = bool(_RE_HAS_STEM_CHAR.search(text))
    has_upper = bool(_RE_HAS_UPPER_CODE.search(text))
    if not (has_digit or has_stem or has_upper):
        return text

    # 0. Markdown formatting, links, bare URLs and common LaTeX math expressions.
    if has_stem:
        if "\\" in text or "^{" in text:
            text = _expand_latex(text)
        if "[" in text and "http" in text:
            text = _RE_MD_LINK.sub(r"\1", text)
        if "#" in text:
            text = _RE_MD_HEADING.sub("", text)
        if ">" in text:
            text = _RE_MD_QUOTE.sub("", text)
        if "|" in text:
            text = _RE_MD_TABLE_SEP.sub("", text)
        if "-" in text or "*" in text or "•" in text:
            text = _RE_MD_BULLET.sub("", text)
        if "`" in text:
            text = _RE_MD_CODE.sub(r"\1", text)
        if "~~" in text:
            text = _RE_MD_STRIKE.sub(r"\1", text)
        if "*" in text:
            text = _RE_MD_BOLD.sub(r"\1", text)
            text = _RE_MD_ITALIC.sub(r"\1", text)
    if "http://" in text or "https://" in text or "www." in text:
        text = _RE_URL.sub(_expand_url, text)

    has_chem = ("⇌" in text) or ("⇄" in text) or any(c in _SUB_CHARS for c in text) or ("⁺" in text) or ("⁻" in text)

    # 1. Decorative brackets/notes, admin abbreviations, legal docs, citations.
    if has_stem:
        text = _RE_DECORATIVE.sub("", text)
        if "@" in text:
            text = _RE_EMAIL.sub(_expand_email, text)
    if has_upper:
        for pattern, repl in _ADMIN_ABBREV:
            text = pattern.sub(repl, text)
        if "/" in text:
            text = _RE_LEGAL_DOC.sub(lambda m: f"{m[1]} trên {m[2]} {_DOMAIN_TERMS[m[3]]}", text)
        text = _RE_TK.sub("thế kỷ ", text)
    if has_stem:
        if "/" in text:
            text = _RE_VERSE_SLASH.sub(", ", text)
        if "&" in text:
            text = _RE_AMPERSAND.sub(" và ", text)
        if "§" in text:
            text = _RE_SECTION.sub(r"mục \1", text)
        if "№" in text:
            text = _RE_NUMERO.sub(r"số \1", text)
    if has_digit:
        text = _RE_PAGE.sub(r"trang \1", text)
        if ":" in text:
            text = _RE_MAP_SCALE.sub(r"1 chia \1", text)

    # 2. Digital life: intl phone, versions, aspect ratios, 24/7, 5G/4K/3D, diameter, music.
    if has_digit:
        # Protect Vietnamese class/room/section labels (e.g. Lớp 12 A, phòng 5 H, lớp 12A và 10B)
        # from single-letter SI units like A (ampere), H (henry), F (farad), C (coulomb).
        text = _RE_VI_LABEL.sub(lambda m: f"{m[1]}{m[2]}{m[3]} {_VI_LETTER[m[4].lower()]}", text)
        while True:
            updated = _RE_VI_LABEL_CHAIN.sub(lambda m: f"{m[1]}{m[2]} {_VI_LETTER[m[3].lower()]}", text)
            if updated == text:
                break
            text = updated
        if "+" in text:
            text = _RE_INTL_PHONE.sub(
                lambda m: "cộng " + " ".join(_DIGITS[int(c)] for c in m[1]) + ", " + ", ".join(
                    " ".join(_DIGITS[int(c)] for c in g) for g in _RE_PHONE_SEP.split(m[2].strip())
                ),
                text,
            )
        if "." in text:
            text = _RE_VER_V.sub(lambda m: "phiên bản " + " chấm ".join(m[1].split(".")), text)
            text = _RE_VER_BARE.sub(lambda m: " chấm ".join(m[1].split(".")), text)
        if ":" in text:
            text = _RE_ASPECT_CTX.sub(r"\1\2 chia \3", text)
            text = _RE_ASPECT_BARE.sub(lambda m: m[1].replace(":", " chia "), text)
            text = _RE_ASPECT_CHAIN.sub(r"\1\2 chia \3", text)
        if "24/7" in text:
            text = _RE_24_7.sub("24 trên 7", text)
        text = _RE_TECH_GEN.sub(r"\1 gờ", text)
        text = _RE_TECH_RES.sub(r"\1 ca", text)
        text = _RE_TECH_DIM.sub(r"\1 đê", text)
        if "Ø" in text:
            text = _RE_DIAMETER.sub(r"phi \1", text)

        # 3. Finance: prefix/suffix currencies & colloquial shorthand (50k, 15tr, 2tr5).
        if has_stem:
            text = _RE_PRE_CUR.sub(
                lambda m: f"{m[2].replace(',', '') if _RE_COMMA_THOUS.fullmatch(m[2]) else m[2]} {_PREFIX_CURRENCY[m[1]]}",
                text,
            )
        text = _RE_SUF_CUR.sub(lambda m: f"{m[1]} {_SUFFIX_CURRENCY[m[2].lower()]}", text)
        text = _RE_SHORTHAND_TR_HALF.sub(
            lambda m: f"{m[1]} triệu " + ("rưỡi" if m[2] == "5" else m[2]),
            text,
        )
        text = _RE_SHORTHAND_TR.sub(r"\1 triệu", text)
        text = _RE_SHORTHAND_K.sub(r"\1 nghìn", text)

        # 4. Geography DMS coordinates & bare DMS angles.
        if "°" in text:
            text = _RE_COORD.sub(
                lambda m: f"{int(m[1])} độ {int(m[2])} phút" + (f" {int(m[3])} giây" if m[3] else "") + f" {_COMPASS[m[4]]}",
                text,
            )
            text = _RE_COORD_DEG.sub(lambda m: f"{int(m[1])} độ {_COMPASS[m[2]]}", text)
            text = _RE_DMS.sub(
                lambda m: f"{int(m[1])} độ {int(m[2])} phút" + (f" {int(m[3])} giây" if m[3] else ""),
                text,
            )
    if has_stem:
        text = _RE_SOLFEGE_ACC.sub(lambda m: f"{_SOLFEGE[m[1].lower()]} {_MATH_SYMBOLS[m[2]]}", text)
        text = _RE_NOTE_ACC.sub(lambda m: f"{_VI_LETTER[m[1].lower()]} {_MATH_SYMBOLS[m[2]]}", text)

    # 5. Computer Science tokens & multi-char operators.
    if has_stem or has_upper:
        text = _RE_CS_LANG.sub(lambda m: f" {_CS_LANG_MAP[m[1]]} ", text)
        if has_digit and ("0x" in text or "0X" in text):
            text = _RE_HEX.sub(
                lambda m: "không ích " + " ".join(_VI_LETTER[c] if c.isalpha() else c for c in m[1].lower()),
                text,
            )
        if "O(" in text:
            text = _RE_BIG_O.sub(_expand_big_o, text)
        if has_stem:
            text = _RE_CS_OP.sub(lambda m: _CS_OP_MAP[m[1]], text)
            if "|" in text:
                text = _RE_MD_TABLE_PIPE.sub(", ", text)

    # 6. Units with dots/exponents, blood pressure, temperatures, degrees, magnification.
    if has_digit:
        if "mmHg" in text:
            text = _RE_BP.sub(r"\1 trên \2 mi li mét thủy ngân", text)
        if "℃" in text or "℉" in text:
            text = _RE_TEMP_UNI.sub(lambda m: f"{m[1]} độ {'xê' if m[2] == '℃' else 'ép'}", text)
        if "°" in text:
            text = _RE_TEMP.sub(lambda m: f"{m[1]} độ {'xê' if m[2] == 'C' else 'ép'}", text)
            text = _RE_DEG.sub(r"\1 độ", text)
        text = _RE_COMP_UNIT.sub(lambda m: f"{m[1]} {_COMPOUND_DOT_SUP_UNITS[m[2]]}", text)
        if "×" in text:
            text = _RE_MAG.sub(r"\1 lần", text)
    if has_stem:
        text = _RE_BARE_COMP_UNIT.sub(lambda m: f" {_COMPOUND_DOT_SUP_UNITS[m[1]]} ", text)

    # 7. Chemistry hydrates, ions, subscript formulas and unambiguous plain formulas.
    if has_stem or has_upper:
        if "H₂O" in text:
            text = _RE_HYDRATE.sub(
                lambda m: f" {_spell_chem_group(m[1])} ngậm " + (f"{m[2]} " if m[2] else "") + "hát hai ô ",
                text,
            )
        if has_stem:
            text = _RE_ION.sub(
                lambda m: f" {_spell_chem_group(m[1])} "
                + (f"{m[2].translate(_SUP_CHARGE_NUM)} " if m[2] else "")
                + ("cộng " if m[3] == "⁺" else "trừ "),
                text,
            )
            text = _RE_CHEM_FORMULA.sub(
                lambda m: f" {_spell_chem_group(m[1])} " if any(c in _SUB_CHARS for c in m[1]) else m[0],
                text,
            )
            text = _RE_VAR_SUB.sub(
                lambda m: f" {_VI_LETTER[m[1].lower()]} {m[2].translate(_SUB_DIGITS)} ",
                text,
            )
            if "→" in text:
                arrow_word = " tạo thành " if has_chem else (" tiến tới " if "∞" in text else " suy ra ")
                text = _RE_CHEM_ARROW.sub(arrow_word, text)
            if "↑" in text or "↓" in text:
                text = _RE_GAS_PPT.sub(lambda m: " bay hơi " if m[1] == "↑" else " kết tủa ", text)
        if has_upper:
            text = _RE_PLAIN_CHEM.sub(lambda m: f" {_spell_chem_group(m[1])} ", text)

    # 8. Domain standard terms (Biology, Chemistry, CS, Finance, Admin, Social Sciences).
    if has_upper:
        text = _RE_TERMS.sub(lambda m: f" {_DOMAIN_TERMS[m[1]]} ", text)

    # 9. ASCII ^ powers, Unicode exponents, remaining SI/imperial/CS units and short codes (A4, M4).
    if has_stem:
        if "^" in text:
            text = _RE_ASCII_POW.sub(
                lambda m: (_VI_LETTER[m[1].lower()] if m[1].isalpha() else m[1]) + _expand_power_text(m[2]),
                text,
            )
        text = _RE_VAR_POWER.sub(lambda m: f"{_VI_LETTER[m[1].lower()]}", text)
        text = _RE_SUP_NUM.sub(_expand_sup, text)
        if "ⁿ" in text:
            text = _RE_SUP_N.sub(" mũ en ", text)
    if has_digit:
        text = _RE_UNIT.sub(lambda m: f"{m[1]} {_UNITS_CS[m[2]]}", text)
        text = _RE_CODE_ALNUM.sub(lambda m: f"{_VI_LETTER[m[1].lower()]} {m[2]}", text)

    # 10. Centered-dot multiplication, Greek letters, Unicode fractions and math operators.
    if has_stem:
        if "·" in text or "⋅" in text:
            text = _RE_DOT_MUL.sub(" nhân ", text)
        text = _RE_GREEK.sub(lambda m: f" {_GREEK[m[1]]} ", text)
        if any(c in _SUB_CHARS for c in text):
            text = _RE_ANY_SUB.sub(lambda m: f" {m[1].translate(_SUB_DIGITS)} ", text)
        text = _RE_FRAC.sub(lambda m: f" {_FRACTIONS[m[1]]} ", text)
        text = _RE_MATH_SYM.sub(lambda m: f" {_MATH_SYMBOLS[m[1]]} ", text)
        has_eq = "=" in text
        text = _RE_MATH_OP.sub(
            lambda m: _MATH_ASCII_OP_MAP[m[1]],
            text,
        )
        if has_eq and " - " in text:
            text = _RE_ASCII_SUB_VAR.sub(
                lambda m: f"{_VI_LETTER[m[1].lower()]} trừ {_VI_LETTER[m[2].lower()]}",
                text,
            )
            text = _RE_ASCII_SUB_NUM.sub(" trừ ", text)
        if "-" in text:
            text = _RE_UNARY_NEG_VAR.sub(lambda m: f"âm {_VI_LETTER[m[1].lower()]}", text)
        text = _RE_ASCII_VAR_OP.sub(lambda m: _VI_LETTER[m[1].lower()], text)
        text = _RE_OP_ASCII_VAR.sub(lambda m: f"{m[1]}{_VI_LETTER[m[2].lower()]}", text)

    return _RE_MULTI_SPACE.sub(" ", text)
