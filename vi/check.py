"""Offline smoke tests. Run after setup from the repo root."""
import os
import subprocess
import sys
import tempfile
import time
import unicodedata
from unittest.mock import patch
import unittest
import wave
from pathlib import Path

from piper_tts import PiperVoice, SynthesisConfig

ROOT = Path(__file__).resolve().parents[1] / ".voices"


class VietnameseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = PiperVoice.load(ROOT / "ngoc_huyen_best.onnx")

    def test_tones(self):
        for word, tone in zip("ma má mà mả mã mạ".split(), "ngang sac huyen hoi nga nang".split()):
            self.assertEqual(self.voice.phonemize(word), [["m", "a", tone]])
        text = "Ngọc Huyền nghĩ mình nên nghỉ một lát."
        self.assertEqual(self.voice.phonemize(text), self.voice.phonemize(unicodedata.normalize("NFD", text)))
        self.assertEqual(self.voice.phonemize("lặng"), [["l", "ăng", "nang"]])
        self.assertEqual(self.voice.phonemize("nghĩ"), [["ngh", "i", "nga"]])
        self.assertEqual(self.voice.phonemize("qua"), [["qu", "a", "ngang"]])

    def test_boundaries(self):
        self.assertEqual(len(self.voice.phonemize("Mai về. Ai đó?")), 2)
        chunks = self.voice.phonemize("mai " * 501)
        self.assertEqual(len(chunks), 11)
        self.assertEqual(sum(c.count("ngang") for c in chunks), 501)
        with patch.dict(os.environ, PIPER_VI_STRICT="1"):
            with self.assertRaisesRegex(ValueError, "2026"):
                PiperVoice(self.voice.session, self.voice.config).phonemize("năm 2026")

    def test_mixed(self):
        from piper_tts.phonemize_vietnamese import _NAMES, _ACRONYMS, _LETTERS
        ph = self.voice.phonemize
        for table in (_NAMES, _ACRONYMS):
            for key, value in table.items():
                self.assertEqual(ph(key), ph(value))
        for value in _LETTERS.values():
            self.assertTrue(ph(value))
        self.assertEqual(ph("Ai dùng AI?"), ph("ai dùng ây ai?"))
        self.assertEqual(ph("CEO dùng USB và API"), ph("xi i ô dùng diu ét bi và ây pi ai"))
        self.assertEqual(ph("Mai xem camera."), ph("Mai xem ca mê ra."))
        self.assertEqual(ph("2026"), ph("hai nghìn không trăm hai mươi sáu"))
        self.assertEqual(ph("0912"), ph("không chín một hai"))
        self.assertEqual(ph("Victoria"), ph("vi to ri ơ"))
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(len(ph("Mai về. Zqxvf. Cô nghỉ.")), 3)
        self.assertEqual(len(ph("camera " * 17)), 2)

    def test_phonetic_and_normalization(self):
        ph = self.voice.phonemize
        self.assertEqual(ph("gì"), [["gi", "i", "huyen"]])
        self.assertEqual(ph("gìn"), [["gi", "in", "huyen"]])
        self.assertEqual(ph("giếng"), [["gi", "iêng", "sac"]])
        self.assertEqual(ph("giết"), [["gi", "iêt", "sac"]])
        self.assertEqual(ph("quýt"), [["qu", "it", "sac"]])
        self.assertEqual(ph("quýnh"), [["qu", "inh", "sac"]])
        self.assertEqual(ph("Ai đó?"), ph("Ai đó."))
        self.assertEqual(ph("(ví dụ)"), ph("ví dụ"))
        self.assertEqual(ph("ô-tô"), ph("ô tô"))
        self.assertEqual(ph("Anh... anh đừng đi!"), ph("Anh, anh đừng đi."))
        self.assertEqual(ph("1.250.000"), ph("một triệu hai trăm năm mươi nghìn"))
        self.assertEqual(ph("75%"), ph("bảy mươi lăm phần trăm"))
        self.assertEqual(ph("14h30"), ph("mười bốn giờ ba mươi phút"))
        self.assertEqual(ph("08:30"), ph("tám giờ ba mươi phút"))
        self.assertEqual(ph("08:05:00 và 08:00:00"), ph("tám giờ năm phút và tám giờ"))
        self.assertEqual(ph("12/05/2026"), ph("mười hai tháng năm năm hai nghìn không trăm hai mươi sáu"))
        self.assertEqual(ph("Ngày 30/4 và 2/9"), ph("Ngày ba mươi tháng tư và hai tháng chín"))
        self.assertEqual(ph("xấp xỉ 3,14."), ph("xấp xỉ ba phẩy mười bốn."))
        self.assertEqual(ph("0912.345.678"), ph("không chín một hai, ba bốn năm, sáu bảy tám"))
        self.assertEqual(ph("1.000.000.000"), ph("một tỷ"))
        self.assertEqual(ph("10-20%,"), ph("mười đến hai mươi phần trăm,"))
        self.assertEqual(ph("1,5-2,5"), ph("một phẩy năm đến hai phẩy năm"))
        self.assertEqual(ph("-5 - 10"), ph("âm năm đến mười"))
        self.assertEqual(ph("Chương IV và Thế kỷ XXI"), ph("Chương bốn và Thế kỷ hai mươi mốt"))
        self.assertEqual(
            ph(unicodedata.normalize("NFD", "Ngày 30/4 và Chương IV")),
            ph("Ngày ba mươi tháng tư và Chương bốn"),
        )
        # Checked syllables without sac/nang fall through to English approximation
        self.assertEqual(ph("git"), ph("ghít"))
        self.assertEqual(ph("studio"), ph("sờ tu đi ô"))

    def test_stem_normalization(self):
        ph = self.voice.phonemize
        self.assertEqual(ph("α + β = 90°"), ph("an pha cộng bê ta bằng chín mươi độ"))
        self.assertEqual(ph("√2 ≈ 1,414"), ph("căn bậc hai của hai xấp xỉ một phẩy bốn một bốn"))
        self.assertEqual(ph("9,8 m/s²"), ph("chín phẩy tám mét trên giây bình phương"))
        self.assertEqual(ph("3 × 10⁸ m/s"), ph("ba nhân mười mũ tám mét trên giây"))
        self.assertEqual(ph("20 m², 25°C, 100 Ω"), ph("hai mươi mét vuông, hai mươi lăm độ xê, một trăm ôm"))
        self.assertEqual(ph("H₂O + CO₂ ⇌ H₂CO₃"), ph("hát hai ô cộng xê ô hai thuận nghịch hát hai xê ô ba"))
        self.assertEqual(ph("pH 7,4 và 120/80 mmHg"), ph("pê hát bảy phẩy bốn và một trăm hai mươi trên tám mươi mi li mét thủy ngân"))
        self.assertEqual(ph("ADN, mRNA, ATP"), ph("a đê en, mờ rờ en a, a tê pê"))
        self.assertEqual(ph("độ phóng đại 40× cho thấy ♂ và ♀"), ph("độ phóng đại bốn mươi lần cho thấy đực và cái"))
        self.assertEqual(ph("5 − 3 = 2, 2 · 3 = 6, x^2"), ph("năm trừ ba bằng hai, hai nhân ba bằng sáu, ích bình phương"))
        self.assertEqual(ph("25℃, 200 Wb, 1,5 N·m, 9,8 m·s⁻²"), ph("hai mươi lăm độ xê, hai trăm vê be, một phẩy năm niu tơn mét, chín phẩy tám mét trên giây bình phương"))
        self.assertEqual(ph("Fe³⁺, SO₄²⁻, H⁺, OH⁻, CuSO₄·5H₂O"), ph("ép e ba cộng, ét ô bốn hai trừ, hát cộng, ô hát trừ, xê u ét ô bốn ngậm năm hát hai ô"))
        self.assertEqual(ph("NaCl và HCl 0,5 M, 285 kJ/mol"), ph("en a xê lờ và hát xê lờ không phẩy năm mô la, hai trăm tám mươi lăm ki lô giun trên mon"))
        self.assertEqual(ph("PCR, IgG, 50 ng/mL, 140 mEq/L, 10 mg/kg"), ph("pê xê rờ, i gờ gê, năm mươi na nô gam trên mi li lít, một trăm bốn mươi mi li đương lượng trên lít, mười mi li gam trên ki lô gam"))
        self.assertEqual(ph("C++, C# trên .NET, O(n log n), 0xFF"), ph("xê cộng cộng, xê thăng trên đót nét, ô lớn của en lốc en, không ích ép ép"))
        self.assertEqual(ph("208 TCN, TK XIX, Hoàng đế Louis XIV"), ph("hai trăm linh tám trước công nguyên, thế kỷ mười chín, Hoàng đế Louis mười bốn"))
        self.assertEqual(ph("21°02′B, 105°51′Đ, 1:100.000, 35‰"), ph("hai mươi mốt độ hai phút bắc, một trăm linh năm độ năm mươi mốt phút đông, một chia một trăm nghìn, ba mươi lăm phần nghìn"))
        self.assertEqual(ph("NXB Văn học, tr. 45, § 2"), ph("nhà xuất bản Văn học, trang bốn mươi lăm, mục hai"))
        self.assertEqual(ph("1.250.000đ, $50, 50k, 2tr5"), ph("một triệu hai trăm năm mươi nghìn đồng, năm mươi đô la, năm mươi nghìn, hai triệu rưỡi"))
        self.assertEqual(ph("VN-Index, P/E, TNHH, CTCP"), ph("vê en in đếch, pê trên e, trách nhiệm hữu hạn, công ty cổ phần"))
        self.assertEqual(ph("PGS.TS An, TP.HCM, Q.1, 100/2019/NĐ-CP"), ph("phó giáo sư tiến sĩ An, thành phố hồ chí minh, quận một, một trăm trên hai nghìn không trăm mười chín nghị định chính phủ"))
        self.assertEqual(ph("27 inch, 350 Nm, 250 HP, Ø12, 6,5 L/100km"), ph("hai mươi bảy in, ba trăm năm mươi niu tơn mét, hai trăm năm mươi mã lực, phi mười hai, sáu phẩy năm lít trên một trăm ki lô mét"))
        self.assertEqual(ph("v1.9.2, 5G, 4K, 300 K, 5g, 16:9 và 16:10, 24/7"), ph("phiên bản một chấm chín chấm hai, năm gờ, bốn ca, ba trăm ken vin, năm gam, mười sáu chia chín và mười sáu chia mười, hai mươi bốn trên bảy"))
        self.assertEqual(ph("+84 912 345 678, 10-20°C"), ph("cộng tám bốn, chín một hai, ba bốn năm, sáu bảy tám, mười đến hai mươi độ xê"))
        self.assertEqual(ph("Đô♯, Si♭, Fa♮ ♪♫"), ph("Đô thăng, Si giáng, pha bình"))
        # Edge-case guards: labels vs units, million ranges, US currency commas, ISO dates/seconds, ASCII math subtraction, chemistry state
        self.assertEqual(ph("Lớp 12A, 12B và 12C, phòng 5 H, khu 3 F, quốc lộ 1A, căn hộ 12A"), ph("Lớp mười hai a, mười hai bê và mười hai xê, phòng năm hát, khu ba ép, quốc lộ một a, căn hộ mười hai a"))
        self.assertEqual(ph("O(n²)"), ph("ô lớn của en bình phương"))
        self.assertEqual(ph("1.000.000-2.000.000đ"), ph("một triệu đến hai triệu đồng"))
        self.assertEqual(ph("1.320,5 điểm và $1,320.50"), ph("một nghìn ba trăm hai mươi phẩy năm điểm và một nghìn ba trăm hai mươi phẩy năm mươi đô la"))
        self.assertEqual(ph("bản v1.9.2"), ph("phiên bản một chấm chín chấm hai"))
        self.assertEqual(ph(r"$9,8\text{ m/s}^2$"), ph("chín phẩy tám mét trên giây bình phương"))
        self.assertEqual(ph("$1,500 và $2,500,000"), ph("một nghìn năm trăm đô la và hai triệu năm trăm nghìn đô la"))
        self.assertEqual(ph("ngày 2026-05-12 lúc 08:30:45"), ph("ngày mười hai tháng năm năm hai nghìn không trăm hai mươi sáu lúc tám giờ ba mươi phút bốn mươi lăm giây"))
        self.assertEqual(ph("5 - 3 = 2, a - b = c, -x + y = 0"), ph("năm trừ ba bằng hai, a trừ bê bằng xê, âm ích cộng i bằng không"))
        self.assertEqual(ph("50% - 60%"), ph("năm mươi phần trăm đến sáu mươi phần trăm"))
        self.assertEqual(ph("CO(NH₂)₂"), ph("xê ô en hát hai hai lần"))
        # Markdown, URLs and LaTeX math expressions
        self.assertEqual(ph("## Tiêu đề\n- **Quan trọng** và `mã`"), ph("Tiêu đề\nQuan trọng và mã"))
        self.assertEqual(ph("Xem [tài liệu](https://github.com/LouisKien/piper-vi)."), ph("Xem tài liệu."))
        self.assertEqual(ph("Mở https://github.com/LouisKien/piper-vi."), ph("Mở liên kết github chấm com."))
        self.assertEqual(ph(r"Kết quả $\frac{3}{4} + \sqrt{2} \approx 2,16$."), ph("Kết quả ba phần bốn cộng căn bậc hai của hai xấp xỉ hai phẩy mười sáu."))
        self.assertEqual(ph(r"Góc $\alpha + \beta = 90^\circ$"), ph("Góc an pha cộng bê ta bằng chín mươi độ"))
        self.assertEqual(ph(r"$10^{-3} + x^{2}$"), ph("mười mũ âm ba cộng ích bình phương"))
        self.assertEqual(ph(r"$\sqrt[3]{8} = 2$ và $100\%$"), ph("căn bậc ba của tám bằng hai và một trăm phần trăm"))
        self.assertEqual(ph(r"$$\frac{a}{b}$$"), ph("a phần bê"))
        self.assertEqual(ph(r"$\sin(x) + \cos(x) = \ln(e)$"), ph("sin ích cộng cốt ích bằng lốc tự nhiên e"))
        self.assertEqual(ph("> Trích dẫn một.\n> Trích dẫn hai."), ph("Trích dẫn một.\nTrích dẫn hai."))
        self.assertEqual(ph("Giá ~~500.000đ~~ còn 50$, xem www.example.com."), ph("Giá năm trăm nghìn đồng còn năm mươi đô la, xem liên kết example chấm com."))
        self.assertEqual(ph("Hệ số α₁, β₂, λ₀"), ph("Hệ số an pha một, bê ta hai, lam đa không"))
        # Exhaustive invariant: every table entry must pass strict-VI and never be bypassed by fast-path.
        from piper_tts import vietnamese_stem as stem
        strict_ph = PiperVoice(self.voice.session, self.voice.config, strict=True).phonemize
        for tbl in (
            stem._VI_LETTER, stem._COMPASS, stem._PREFIX_CURRENCY, stem._SUFFIX_CURRENCY,
            stem._TLD_READ, stem._SOLFEGE, stem._GREEK, stem._FRACTIONS,
            stem._MATH_SYMBOLS, stem._COMPOUND_DOT_SUP_UNITS, stem._UNITS_CS, stem._DOMAIN_TERMS,
            stem._LATEX_CMDS,
        ):
            for val in tbl.values():
                self.assertTrue(strict_ph(val), val)
        for key, expected in stem._DOMAIN_TERMS.items():
            self.assertIn(expected, stem.normalize_stem(f"xem {key} nhé"), key)
        for key in stem._PLAIN_CHEM:
            self.assertIn(stem._spell_chem_group(key), stem.normalize_stem(f"chất {key} này"), key)
        for key, expected in stem._UNITS_CS.items():
            self.assertIn(expected, stem.normalize_stem(f"đạt 5 {key} nhé"), key)
        for key, expected in stem._COMPOUND_DOT_SUP_UNITS.items():
            self.assertIn(expected, stem.normalize_stem(f"đạt 5 {key} nhé"), key)
        self.assertIn("pê hát", stem.normalize_stem("chữ “pH” này"))

    def test_custom_names(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "names.json"
            path.write_text('{"Louis": "lu ích", "ATP": "ây ti pi", "M4": "em bốn"}', encoding="utf-8")
            with patch.dict(os.environ, PIPER_VI_LEXICON=str(path)):
                ph = PiperVoice(self.voice.session, self.voice.config).phonemize
                self.assertEqual(ph("Louis"), ph("lu ích"))
                self.assertNotEqual(ph("louis"), ph("lu ích"))
                # Custom lexicon entries take precedence over built-in STEM/code normalization.
                self.assertEqual(ph("ATP và M4"), ph("ây ti pi và em bốn"))
                # Raw PUA sentinel bytes in input must never crash placeholder restoration.
                self.assertEqual(ph("ATP \ue000\ue029\ue001"), ph("ây ti pi"))

    def test_lexicon_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "names.json"
            path.write_text('{"Louis":"mai"}', "utf-8")
            old = PiperVoice(self.voice.session, self.voice.config, lexicon=path)
            path.write_text('{"Louis":"hoa"}', "utf-8")
            new = PiperVoice(self.voice.session, self.voice.config, lexicon=path)
            self.assertEqual(old.phonemize("Louis"), self.voice.phonemize("mai"))
            self.assertEqual(new.phonemize("Louis"), self.voice.phonemize("hoa"))
            path.write_text('{"Louis":"camera"}', "utf-8")
            with self.assertRaisesRegex(ValueError, "Louis"):
                PiperVoice(self.voice.session, self.voice.config, lexicon=path)

    def test_limits(self):
        ph = self.voice.phonemize
        self.assertEqual(ph("John_Smith"), ph("John Smith"))
        self.assertEqual(ph("mai" + "," * 5000 + " hoa"), ph("mai, hoa"))
        with self.assertRaises(ValueError):
            ph("a" * 1025)
        with self.assertRaises(ValueError):
            ph("1" * 1025)
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(ph("xin 你好"), ph("xin"))
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(ph("chào你 bạn."), ph("chào bạn."))
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(ph("ViệtБNam"), ph("Việt Nam"))
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(ph("---"), [])
        self.assertEqual(ph("ng\u200bười đư\u00adợc"), ph("người được"))
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(ph("Tôi đưọc gặp nguời bạn, má\u0300 ơi."), ph("Tôi được gặp người bạn, má ơi."))
        self.assertEqual(ph("Café"), ph("cafe"))
        strict_ph = PiperVoice(self.voice.session, self.voice.config, strict=True).phonemize
        with self.assertRaises(ValueError):
            strict_ph("xin 你好")
        with self.assertRaises(ValueError):
            strict_ph("đưọc")
        with self.assertRaises(ValueError):
            strict_ph("...")
        # Adversarial chemical strings must stay linear-time (no ReDoS backtracking).
        from piper_tts.vietnamese_stem import normalize_stem
        for payload in ("H₂" * 2048, "H₂" * 1000 + "x", "(OH)" * 1024 + "₂"):
            t0 = time.perf_counter()
            normalize_stem(payload)
            self.assertLess(time.perf_counter() - t0, 0.05)

    def test_lazy_input(self):
        def paragraphs():
            yield "Mai về."
            raise RuntimeError("end of producer")

        stream = self.voice.synthesize_stream(paragraphs())
        self.assertTrue(next(stream).audio_int16_bytes)
        with self.assertRaisesRegex(RuntimeError, "producer"):
            next(stream)
        stream = self.voice.synthesize("Mai về. " + "a" * 1025)
        self.assertTrue(next(stream).audio_int16_bytes)
        with self.assertRaises(ValueError):
            next(stream)

    def test_atomic_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "out.wav"
            out.write_bytes(b"previous")
            command = [sys.executable, "-m", "piper_tts", "-m",
                       str(ROOT / "ngoc_huyen_best.onnx"), "-f", str(out), "--threads", "2"]

            def run(text, *extra):
                return subprocess.run([*command, *extra], input=text, encoding="utf-8", capture_output=True,
                                      env=dict(os.environ, PYTHONUTF8="1"), timeout=90)

            for text, extra in [("", ()), ("...\n", ()), ("Mai về.\n你好\n", ("--strict-vi",)), ("Xin chào.\n...\n", ("--strict-vi",))]:
                self.assertNotEqual(run(text, *extra).returncode, 0)
                self.assertEqual(out.read_bytes(), b"previous")
                self.assertEqual(list(out.parent.iterdir()), [out])
            result = run("Xin chào.\n---\nJohn_Smith\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            with wave.open(str(out)) as wav:
                self.assertGreater(wav.getnframes(), 100)
            # Trailing '--' with nothing after it still reads text from stdin.
            dash_res = run("Xin chào.\n", "--")
            self.assertEqual(dash_res.returncode, 0, dash_res.stderr)
            # --output-dir skips separator lines safely in normal mode.
            out_dir = Path(directory) / "dir_out"
            dir_cmd = [sys.executable, "-m", "piper_tts", "-m",
                       str(ROOT / "ngoc_huyen_best.onnx"), "-d", str(out_dir), "--threads", "2"]
            dir_res = subprocess.run(dir_cmd, input="Xin chào.\n---\nMai về.\n", encoding="utf-8",
                                     capture_output=True, env=dict(os.environ, PYTHONUTF8="1"), timeout=90)
            self.assertEqual(dir_res.returncode, 0, dir_res.stderr)
            self.assertEqual(len(list(out_dir.glob("*.wav"))), 2)

    def test_http_limits(self):
        try:
            from piper_tts import http_server
        except ImportError:
            self.skipTest("Optional HTTP dependencies unavailable")
        argv = ["piper", "-m", str(ROOT / "ngoc_huyen_best.onnx"), "--single-voice"]
        with patch.object(sys, "argv", argv), patch.object(http_server.Flask, "run", autospec=True) as run:
            http_server.main()
        app = run.call_args.args[0]
        with app.test_client() as client:
            self.assertEqual(client.get("/all-voices").status_code, 403)
            self.assertEqual(client.post("/download", json={}).status_code, 403)
            self.assertEqual(list(client.get("/voices").get_json()), ["ngoc_huyen_best"])
            # Enter a second request while synthesis owns the lock.
            original = PiperVoice.synthesize

            def busy(voice, *args, **kwargs):
                with app.test_client() as other:
                    response = other.post("/synthesize", json={"text": "Xin chào."})
                    self.assertEqual(response.status_code, 429)
                yield from original(voice, *args, **kwargs)

            with patch.object(PiperVoice, "synthesize", busy):
                with client.post("/synthesize", json={"text": "Mai về."}) as result:
                    self.assertEqual(result.status_code, 200)

            for payload, code in [
                ({"text": "Mai về.", "voice": "other"}, 404),
                ({"text": "mai " * 1025}, 413),
                ({"text": "Mai về.", "sentence_silence": 1000}, 400),
                ({"text": "..."}, 422),
            ]:
                self.assertEqual(client.post("/synthesize", json=payload).status_code, code)
            with client.post("/synthesize", json={"text": "Mai về."}) as response:
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.data.startswith(b"RIFF"))
            self.assertFalse(client.get("/info").get_json()["last"]["text"])
        # Verify --lexicon and --strict-vi CLI options on HTTP server.
        with tempfile.TemporaryDirectory() as directory:
            lex = Path(directory) / "names.json"
            lex.write_text('{"Zed": "dét"}', encoding="utf-8")
            argv_strict = [
                "piper", "-m", str(ROOT / "ngoc_huyen_best.onnx"),
                "--single-voice", "--lexicon", str(lex), "--strict-vi",
            ]
            with patch.object(sys, "argv", argv_strict), patch.object(http_server.Flask, "run", autospec=True) as run2:
                http_server.main()
            with run2.call_args.args[0].test_client() as strict_client:
                with strict_client.post("/synthesize", json={"text": "Zed."}) as r:
                    self.assertEqual(r.status_code, 200)
                self.assertEqual(strict_client.post("/synthesize", json={"text": "năm 2026"}).status_code, 400)
        # Verify create_app_from_env WSGI factory, /health and Bearer API key authentication.
        with patch.dict(
            os.environ,
            PIPER_HTTP_MODEL=str(ROOT / "ngoc_huyen_best.onnx"),
            PIPER_HTTP_SINGLE_VOICE="1",
            PIPER_API_KEY="secret-token",
        ):
            wsgi_app = http_server.create_app_from_env()
        with wsgi_app.test_client() as authed:
            self.assertEqual(authed.get("/health").status_code, 200)
            self.assertEqual(authed.post("/synthesize", json={"text": "Mai về."}).status_code, 401)
            self.assertEqual(
                authed.post("/synthesize", json={"text": "Mai về."}, headers={"Authorization": "Bearer wrong"}).status_code,
                401,
            )
            with authed.post("/synthesize", json={"text": "Mai về."}, headers={"Authorization": "Bearer secret-token"}) as r:
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.data.startswith(b"RIFF"))
        # Verify malformed JSON on /download returns 400 (not 500) when single_voice is disabled.
        args_open = http_server.build_arg_parser().parse_args(["-m", str(ROOT / "ngoc_huyen_best.onnx")])
        with http_server.create_app(args_open).test_client() as open_client:
            self.assertEqual(open_client.post("/download", data=b"{bad json").status_code, 400)
            self.assertEqual(open_client.post("/download", json={}).status_code, 400)
            self.assertEqual(open_client.post("/download", json={"voice": "../evil"}).status_code, 400)

    def test_audio(self):
        with wave.open(str(ROOT / "demo.wav")) as wav:
            self.assertEqual((wav.getframerate(), wav.getnchannels()), (22050, 1))
            self.assertGreater(wav.getnframes(), 22050)
        cfg = self.voice.config
        self.assertEqual((cfg.noise_scale, cfg.noise_w_scale, cfg.length_scale), (0.85, 0.95, 0.9))
        def render(noise, noise_w):
            syn = SynthesisConfig(noise_scale=noise, noise_w_scale=noise_w)
            return next(self.voice.synthesize("Bà bảo cơn bão đã qua.", syn)).audio_int16_bytes

        self.assertEqual(len(render(None, 0)), len(render(None, 0)))
        pcm = render(0, 0)
        self.assertTrue(any(pcm))
        self.assertEqual(pcm, render(0, 0))
        # Unpunctuated Vietnamese headings receive a terminal '.' during synthesis
        # so final checked consonants are not clipped.
        heading_chunk = next(self.voice.synthesize("Ghi chú học tập và tài liệu kỹ thuật", SynthesisConfig(noise_scale=0, noise_w_scale=0)))
        self.assertEqual(heading_chunk.phonemes[-1], ".")


if __name__ == "__main__":
    unittest.main()
