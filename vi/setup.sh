#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
"${PYTHON:-python3.12}" -m venv .venv-vi
py=.venv-vi/bin/python
if [[ -f .venv-vi/Scripts/python.exe ]]; then py=.venv-vi/Scripts/python.exe; fi
export PYTHONUTF8=1
"$py" -m pip install --only-binary=:all: numpy==2.5.5 onnxruntime==1.32.0 pathvalidate==3.3.1 cmudict==1.1.3
# Only the syllable backend is needed. No native eSpeak build.
"$py" - <<'PY'
import pathlib, sysconfig
pathlib.Path(sysconfig.get_path("purelib"), "piper_vi.pth").write_text(str(pathlib.Path("src").resolve())+"\n")
PY
"$py" vi/assets.py
"$py" -m piper_tts -m .voices/ngoc_huyen_best.onnx -f .voices/demo.wav -- "Bà bảo cơn bão đã qua. Mai nghĩ mình nên nghỉ một lát."
echo "OK: .voices/demo.wav"
