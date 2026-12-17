# Piper VI · Ngọc Huyền Best

Fork từ OHF-Voice/piper1-gpl v1.9.2. Bổ sung `phoneme_type="vietnamese"` cho **inference Python và CLI Python**. Giữ nguyên API Piper. Bản này dành cho đầu vào tiếng Việt đã chuẩn hóa. Bạn vẫn dùng pipeline riêng để dịch, xử lý tên, số, chia chương và ghép audio.

## Chạy trên Apple Silicon

Dùng macOS 14 trở lên, Terminal arm64, Python 3.12 và curl. Nếu cần, cài Python bằng `brew install python@3.12`. Tránh cài chồng bản PyPI vào môi trường này.

```bash
git clone https://github.com/LouisKien/piper-vi.git
cd piper-vi
bash vi/setup.sh
afplay .voices/demo.wav
.venv-vi/bin/python vi/check.py
```

Setup tạo venv riêng và trỏ tới thư mục src hiện tại bằng file .pth. Nếu chuyển thư mục repo hãy chạy lại setup. Chỉ backend tiếng Việt cần được dùng trong cài đặt tối giản này. Các giọng eSpeak cần build native theo hướng dẫn upstream ở dưới. Lần đầu cần mạng để cài thư viện và tải model khoảng 64 MB cùng bảng âm vị từ [tts-ngochuyen-v2](https://huggingface.co/datasets/lamyaya88a/tts-ngochuyen-v2). Script khóa revision, kiểm SHA-256 và tạo cấu hình riêng cạnh model. Các lần inference sau chạy offline. Kiểm tra quyền sử dụng giọng trước khi phân phối. Giấy phép của mã Piper không cấp quyền cho model bên ngoài.

## Tên riêng và từ tiếng Anh xen trong truyện

Cập nhật bằng `git pull --ff-only` rồi chạy lại `bash vi/setup.sh` để cài cmudict. Khi đọc, mọi âm tiết vẫn đi qua Ngọc Huyền Best. Không gọi dịch vụ hay chuyển sang giọng khác.

```bash
printf '%s\n' '{"Louis":"lu i","Morgan":"mo gân"}' > .voices/names.json
export PIPER_VI_LEXICON="$PWD/.voices/names.json"
.venv-vi/bin/python -m piper_tts -m .voices/ngoc_huyen_best.onnx -f .voices/mix.wav \
  -- "Louis mở camera trên chiếc iPhone. Morgan vừa đến London."
afplay .voices/mix.wav
```

- Từ điển riêng dùng JSON UTF-8, phân biệt hoa thường, mỗi khóa một từ, mỗi giá trị là các tiếng Việt hợp lệ cách nhau bằng dấu cách. Đặt biến môi trường trước khi khởi tạo worker. Khởi động lại worker nếu sửa file. Giữ một bản từ điển cố định cho cả truyện.
- Sau từ điển riêng, engine áp dụng tên và viết tắt thông dụng, ưu tiên âm tiết tiếng Việt, rồi xấp xỉ phát âm theo CMUdict nếu có. Ví dụ AI đọc “ây ai”, còn Ai vẫn đọc “ai”. Nếu tên tiếng Anh trùng âm Việt như Long, thêm vào từ điển theo ngữ cảnh. Với cụm từ nhiều tiếng hoặc từ ghép có gạch nối, chuẩn hóa cả cụm trong pipeline trước.
- Từ lạ chưa tra được sẽ đánh vần và ghi cảnh báo. Chữ số đọc rời. Một số ký hiệu hoặc chữ ngoài bảng Latin bị bỏ qua kèm cảnh báo. Hãy chuẩn hóa số, ngày tháng, đơn vị, URL và văn bản ngoài tiếng Anh/Việt trong pipeline. Cách đọc tiếng Anh là gần đúng, nên nghe thử tên lặp lại nhiều và ghi đè khi cần.
- Đặt `PIPER_VI_STRICT=1` để chỉ chấp nhận từ điển riêng và âm tiết Việt, báo lỗi khi không mã hóa được. Chạy kiểm thử mặc định với cả hai biến chưa đặt. Gỡ bằng `unset PIPER_VI_STRICT PIPER_VI_LEXICON`.

## Gọi từ pipeline qua CLI

```bash
source .venv-vi/bin/activate
python -m piper_tts -m .voices/ngoc_huyen_best.onnx -f .voices/test.wav \
  --sentence-silence 0.4 -- "Mai nghĩ mình nên nghỉ một lát. Bà bảo cơn bão đã qua."
afplay .voices/test.wav
```

Dùng `-i chapter.txt` thay phần từ `--` trở đi để đọc file UTF-8. Có thể gọi đường dẫn tuyệt đối đến .venv-vi/bin/python và model từ tiến trình khác. Dùng `--output-raw` thay cho `-f ...` để nhận PCM signed 16-bit mono 22050 Hz trên stdout.

## Gọi trực tiếp bằng Python

Load một lần trong mỗi worker. Đưa từng câu hoặc đoạn đã chuẩn hóa vào cùng voice. Với môi trường Python 3.12 riêng chưa cài piper-tts, cài các gói ghi trong vi/setup.sh và thêm đường dẫn tuyệt đối tới src của fork vào PYTHONPATH.

```python
import wave
from piper_tts import PiperVoice, SynthesisConfig

voice = PiperVoice.load(".voices/ngoc_huyen_best.onnx")
cfg = SynthesisConfig(noise_scale=0.4, noise_w_scale=0.0,
                      length_scale=1.0, sentence_silence=0.4)
with wave.open(".voices/chapter.wav", "wb") as out:
    voice.synthesize_wav("Mai nghĩ mình nên nghỉ một lát. Ngoài sân, gió vẫn thổi.", out, cfg)

# Với pipeline ghép PCM riêng, mỗi chunk không kèm khoảng nghỉ giữa câu.
for chunk in voice.synthesize("Cô lặng lẽ đứng dậy.", cfg):
    pcm = chunk.audio_int16_bytes
```

- Mặc định giữ noise_w bằng 0 để ổn định thời lượng. Muốn kiểm tra khả năng tái tạo cùng câu, đặt thêm `noise_scale=0.0` hoặc `--noise-scale 0`. Không đảm bảo PCM giống từng byte giữa các nền tảng. Giữ cùng commit, model, môi trường và cách chia đoạn cho cả cuốn.
- Backend tái dựng từ bảng ID của model. Mỗi âm tiết gồm âm đầu nếu có, vần và thanh. Dùng Unicode để tách dấu. Đây là cách tái dựng thử nghiệm, chưa có bộ phiên âm gốc để đối chiếu. Không dùng file JSON eSpeak tiếng Anh đi kèm bản Best. Giữ các cấu hình eSpeak thông thường cho Original và Mix.
- Dấu kết câu và xuống dòng tách lượt tổng hợp. Ưu tiên ngắt ở dấu phẩy sau 30 tiếng và giới hạn 50 tiếng mỗi lượt. Với sách dài, gửi từng đoạn để giới hạn bộ nhớ. Mục từ tự đặt không hợp lệ sẽ báo ValueError. Dùng voice.phonemize(text) để kiểm tra trước.
- Chỉ thay đổi nhánh inference Python. Chưa thêm training hay backend C++ cho kiểu âm vị này.

---

## Upstream Piper

![Piper](etc/logo.png)

A fast and local neural text-to-speech engine that embeds [espeak-ng][] for phonemization.

Install with:

``` sh
pip install piper-tts
```

* 🎧 [Samples][samples]
* 💡 [Demo][demo]
* 🗣️ [Voices][voices]
* ⚖️ [Voice licensing][licensing]
* 💼 [Commercial use][commercial-use]
* 🖥️ [Command-line interface][cli]
* 🌐 [Web server][api-http]
* 🐍 [Python API][api-python]
* 🔧 [C/C++ API][libpiper]
* 🏋️ [Training new voices][training]
* 🛠️ [Building manually][building]

---

## Looking for Maintainers

The Open Home Foundation is looking for maintainers for Piper! If you're interested, please send a message to voice@openhomefoundation.org

---

People/projects using Piper:

* [Home Assistant](https://github.com/home-assistant/addons/blob/master/piper/README.md)
* [NVDA - NonVisual Desktop Access](https://www.nvaccess.org/post/in-process-8th-may-2023/#voices)
* [Image Captioning for the Visually Impaired and Blind: A Recipe for Low-Resource Languages](https://www.techrxiv.org/articles/preprint/Image_Captioning_for_the_Visually_Impaired_and_Blind_A_Recipe_for_Low-Resource_Languages/22133894)
* [Video tutorial by Thorsten Müller](https://youtu.be/rjq5eZoWWSo)
* [Open Voice Operating System](https://github.com/OpenVoiceOS/ovos-tts-plugin-piper)
* [JetsonGPT](https://github.com/shahizat/jetsonGPT)
* [LocalAI](https://github.com/go-skynet/LocalAI)
* [Lernstick EDU / EXAM: reading clipboard content aloud with language detection](https://lernstick.ch/)
* [Natural Speech - A plugin for Runelite, an OSRS Client](https://github.com/phyce/rl-natural-speech)
* [mintPiper](https://github.com/evuraan/mintPiper)
* [Vim-Piper](https://github.com/wolandark/vim-piper)
* [POTaTOS](https://www.youtube.com/watch?v=Dz95q6XYjwY)
* [Narration Studio](https://github.com/phyce/Narration-Studio)
* [Basic TTS](https://basictts.com/) - Simple online text-to-speech converter.
* [QuickPiperAudiobook](https://github.com/C-Loftus/QuickPiperAudiobook/) - Create audiobooks from any text content in one command
* [Apple Piper App](https://github.com/piper-tts-apps/piper-app-apple) - Native iOS/macOS app for offline Piper text-to-speech.
* [asterisk-ai-voice-agent](https://github.com/ictinnovations/asterisk-ai-voice-agent) - Self-hosted AI voice agent for Asterisk phone calls, with Piper as the default local voice
* [piper-tts-server](https://github.com/ictinnovations/piper-tts-server) - Paced, streaming Piper output for real-time voice pipelines (Asterisk AudioSocket, RTP, WebSocket)
* [Tsubaki TTS Engine](https://github.com/MrHryhorii/SmartStack/tree/main/ONNX_Runner) - Local C#/.NET TTS server using Piper, with OpenVoice V2 voice cloning, real-time streaming, and an OpenAI-compatible API for Windows and Linux.
* [VocaRead](https://apps.apple.com/us/app/vocaread/id6757822401) - iOS ebook reader with offline Piper voices through sherpa-onnx.
* [ambivox](https://github.com/whispem/ambivox) - Self-hosted voice calls with live translation, speaking with Piper voices

Bindings to use Piper in programming languages other than Python and C/C++:

* Java: [Piper JNI](https://github.com/jvoice-project/piper-jni)

[![A library from the Open Home Foundation](https://www.openhomefoundation.org/badges/ohf-library.png)](https://www.openhomefoundation.org/)

<!-- Links -->
[espeak-ng]: https://github.com/espeak-ng/espeak-ng
[cli]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md
[api-http]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_HTTP.md
[api-python]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md
[training]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md
[building]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/BUILDING.md
[voices]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md
[licensing]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
[commercial-use]: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md
[samples]: https://rhasspy.github.io/piper-samples
[demo]: https://rhasspy.github.io/piper-samples/demo.html
[libpiper]: https://github.com/OHF-Voice/piper1-gpl/tree/main/libpiper
