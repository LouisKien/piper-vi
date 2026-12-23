"""Đo Piper VI CPU trên macOS/Linux. Chạy trong thư mục gốc của fork.

.venv-vi/bin/python vi/benchmark.py --threads 0,1,2,3,4,6,8 --rounds 2
.venv-vi/bin/python vi/benchmark.py --threads 3 --rounds 12 --input chapter.txt
0 dùng cấu hình mặc định ONNX Runtime. Một tiến trình mới cho mỗi cấu hình.
Mỗi dòng kết quả là một lượt đã làm nóng. Ghi CSV ra stdout, log ra stderr.
Giữ từng dòng văn bản ngắn. Không giữ lại PCM hay gửi dữ liệu ra ngoài.
"""
import argparse
import csv
import hashlib
import os
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path

SAMPLE = """Xin chào, đây là London. Ở nhà mình đã hết mưa chưa?
Người phụ nữ trong tai nghe bật cười. Có tiếng đồng xu rơi xuống, lăn một vòng trên mặt gỗ rồi im bặt.
Tôi tháo tai nghe ra, nhìn cô gái tóc đỏ đang ngồi bên kia bàn.
Alice, cô lấy đoạn ghi âm này ở đâu?
Trong con cá.
Cô ấy nói rất nghiêm túc. Rồi cô mở túi xách, lấy ra một con cá chép bằng thiếc, đặt xuống giữa hai tách trà.
Bụng cá có một khe hẹp vừa đủ nhét đồng xu. Trên lưng nó, ai đó đã dùng sơn móng tay màu hồng viết hai chữ méo xệch.
Chuyện đó xảy ra ở Hải Phòng, cách đây hai mươi sáu năm.
Tôi nhìn thấy Victoria bước vào, tay cầm chiếc iPhone vừa mua ở New York.
Cô ấy mở camera rồi đưa cho tôi xem đoạn video.
Bà bảo cơn bão đã qua, nhưng ngoài sân, gió vẫn thổi ào ào.
Mai nghĩ mình nên nghỉ một lát. Chỉ còn nửa giờ nữa thôi."""
FIELDS = "threads arena round load_s warm_rss_mib chunks audio_s wall_s realtime_x p95_line_ms rss_mib peak_mib".split()


def rss():
    if sys.platform == "darwin":
        kb = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(os.getpid())]))
    else:
        kb = int(next(x for x in Path("/proc/self/status").read_text().splitlines()
                      if x.startswith("VmRSS:")).split()[1])
    return round(kb / 1024, 2)


def peak():
    n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(n / (1048576 if sys.platform == "darwin" else 1024), 2)


def lines(path):
    if path is None:
        yield from SAMPLE.splitlines()
    else:
        with path.open(encoding="utf-8-sig") as f:
            for line in f:
                if line.strip():
                    yield line.strip()


def model_hash(src):
    with src.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def worker(args):
    import numpy as np
    import onnxruntime as ort
    from piper_tts import PiperVoice, SynthesisConfig
    src = args.model
    cfg = Path(str(src) + ".json")
    print(platform.platform(), platform.machine(), sys.version.split()[0], ort.__version__,
          "sha256", model_hash(src),
          hashlib.sha256(cfg.read_bytes()).hexdigest(), file=sys.stderr)
    lexicon = os.getenv("PIPER_VI_LEXICON")
    start = time.monotonic()
    voice = PiperVoice.load(src, threads=args.worker, cpu_mem_arena=not args.no_arena)
    cfg = voice.config
    print("lexicon_sha256", model_hash(Path(lexicon)) if lexicon else "-",
          "strict", os.getenv("PIPER_VI_STRICT") == "1",
          f"noise={cfg.noise_scale} noise_w={cfg.noise_w_scale} length={cfg.length_scale}", file=sys.stderr)
    syn = SynthesisConfig()
    loaded = round(time.monotonic() - start, 3)
    for text in ("Victoria về London.", *SAMPLE.splitlines()[:3]):
        for chunk in voice.synthesize(text, syn):
            _ = len(chunk.audio_int16_bytes)
    baseline = rss()
    for idx in range(1, args.rounds + 1):
        lat = []
        size = count = 0
        start = time.monotonic()
        for i, line in enumerate(lines(args.input), 1):
            old = count
            t = time.monotonic()
            for chunk in voice.synthesize(line, syn):
                if not chunk.audio_float_array.size or not np.isfinite(chunk.audio_float_array).all():
                    raise ValueError(f"Invalid PCM on line {i}")
                size += len(chunk.audio_int16_bytes)
                count += 1
            if count == old:
                raise ValueError(f"No speech on line {i}")
            lat.append((time.monotonic() - t) * 1000)
        elapsed = time.monotonic() - start
        if not count:
            raise ValueError("Empty input")
        audio = size / (2 * voice.config.sample_rate)
        csv.writer(sys.stdout).writerow([args.worker, int(not args.no_arena), idx, loaded,
            baseline, count, round(audio, 3), round(elapsed, 3), round(audio / elapsed, 2),
            round(float(np.percentile(lat, 95)), 1), rss(), peak()])
        sys.stdout.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--threads", default="0,2,3,4")
    p.add_argument("--model", type=Path, default=Path(".voices/ngoc_huyen_best.onnx"))
    p.add_argument("--rounds", type=int, default=2)
    p.add_argument("--input", type=Path)
    p.add_argument("--no-arena", action="store_true")
    p.add_argument("--worker", type=int, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.rounds < 1:
        p.error("rounds must be positive")
    if args.worker is None:
        csv.writer(sys.stdout).writerow(FIELDS)
        sys.stdout.flush()
        for threads in args.threads.split(","):
            subprocess.run([sys.executable, __file__, *sys.argv[1:], "--worker", threads], check=True)
    else:
        worker(args)
