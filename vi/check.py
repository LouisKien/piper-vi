"""Offline smoke tests. Run after setup from the repo root."""
import os
import tempfile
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
                self.voice.phonemize("năm 2026")

    def test_mixed(self):
        from piper_tts.phonemize_vietnamese import _NAMES, _ACRONYMS, _LETTERS
        ph = self.voice.phonemize
        for table in (_NAMES, _ACRONYMS):
            for key, value in table.items():
                self.assertEqual(ph(key), ph(value))
        for value in _LETTERS.values():
            self.assertTrue(ph(value))
        self.assertEqual(ph("Ai dùng AI?"), ph("ai dùng ây ai?"))
        self.assertEqual(ph("Mai xem camera."), ph("Mai xem ca mê ra."))
        self.assertEqual(ph("2026"), ph("hai không hai sáu"))
        self.assertEqual(ph("Victoria"), ph("vi to ri ơ"))
        with self.assertLogs("piper_tts.phonemize_vietnamese", level="WARNING"):
            self.assertEqual(len(ph("Mai về. Zqxvf. Cô nghỉ.")), 3)
        self.assertEqual(len(ph("camera " * 17)), 2)

    def test_custom_names(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "names.json"
            path.write_text('{"Louis": "lu ích"}', encoding="utf-8")
            with patch.dict(os.environ, PIPER_VI_LEXICON=str(path)):
                ph = self.voice.phonemize
                self.assertEqual(ph("Louis"), ph("lu ích"))
                self.assertEqual(ph("louis"), ph("lu i"))

    def test_audio(self):
        with wave.open(str(ROOT / "demo.wav")) as wav:
            self.assertEqual((wav.getframerate(), wav.getnchannels()), (22050, 1))
            self.assertGreater(wav.getnframes(), 22050)
        cfg = self.voice.config
        self.assertEqual((cfg.noise_scale, cfg.noise_w_scale, cfg.length_scale), (0.4, 0, 1))
        def render(noise):
            syn = SynthesisConfig(noise_scale=noise)
            return next(self.voice.synthesize("Bà bảo cơn bão đã qua.", syn)).audio_int16_bytes

        self.assertEqual(len(render(None)), len(render(None)))
        pcm = render(0)
        self.assertTrue(any(pcm))
        self.assertEqual(pcm, render(0))


if __name__ == "__main__":
    unittest.main()
