"""Install the pinned voice, independently of the Piper source."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

BASE = "https://huggingface.co/datasets/lamyaya88a/tts-ngochuyen-v2/resolve/bb23275bb1468d573e71b3a9584cb1e28e614e11/"
ROOT = Path(__file__).resolve().parents[1] / ".voices"
MODEL = "ngoc_huyen_best.onnx"
DIGESTS = {
    MODEL: "7019c6776596ea44bea9f3359ea68cc68be2b27fdefb62d7e6458f0fc9c1d148",
    "phoneme_map.json": "e29fcbefe6e5eb69ee6982cbb76a9dc960a1c7c85904c5be8432d0765adcdfce",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(name, expected):
    target = ROOT / name
    if target.exists() and digest(target) == expected:
        return
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp) / name
        subprocess.run(
            ["curl", "-fSL", "--retry", "3", "--connect-timeout", "20",
             "--speed-time", "30", "--speed-limit", "1024", "--max-time", "300",
             BASE + name, "-o", str(path)],
            check=True,
        )
        if digest(path) != expected:
            raise ValueError(f"SHA-256 mismatch for {name}")
        path.replace(target)


def install():
    ROOT.mkdir(exist_ok=True)
    for name, expected in DIGESTS.items():
        fetch(name, expected)
    cfg = {
        "audio": {"sample_rate": 22050}, "espeak": {"voice": "vi"},
        "phoneme_type": "vietnamese", "num_symbols": 256, "num_speakers": 1,
        "inference": {"noise_scale": 0.85, "noise_w": 0.95, "length_scale": 0.9},
        "phoneme_id_map": json.loads((ROOT / "phoneme_map.json").read_text("utf8")),
    }
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        config = Path(tmp) / (MODEL + ".json")
        config.write_text(json.dumps(cfg, indent=2), encoding="utf8", newline="\n")
        config.replace(ROOT / config.name)


if __name__ == "__main__":
    install()
