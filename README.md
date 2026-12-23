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
- Từ lạ chưa tra được sẽ đánh vần và ghi cảnh báo. Ở chế độ thường, engine tự động đọc số, ngày, giờ, phần trăm, số La Mã (`I..C` theo ngữ cảnh, số bắt đầu bằng `0` như số điện thoại vẫn đọc từng chữ số) cùng bộ quy ước chuẩn trong `vietnamese_stem.py` cho: Khoa học Tự nhiên (Toán, Lý/SI kể cả mũ âm `m·s⁻²`/`g·mol⁻¹`, Hóa gồm ion `Fe³⁺`/`SO₄²⁻`, muối ngậm nước `CuSO₄·5H₂O` và công thức phổ biến, Sinh/Y sinh `ADN`/`mRNA`/`PCR`/`mmHg`/`mg/kg`), Khoa học Máy tính (`C++`, `C#`, `.NET`, `O(n log n)`, `0xFF`, `UTF-8`, `Gbps`...), Khoa học Xã hội (Sử `TCN`/`SCN`, Địa tọa độ `21°02′B`, tỉ lệ `1:100.000`, `m³/s`, `‰`, Văn học `NXB`, `tr. 45`, `§`, `/` ngắt câu thơ), Tài chính – Kinh tế (tiền tệ `đ`/`$`/`€`/`£`/`¥`/`₩`/`฿`, `50k`/`2tr5`, `VN-Index`, `GDP`, `P/E`, `TNHH`, `CTCP`), Hành chính – Pháp luật VN (`TP.HCM`, `Q.1`, `PGS.TS`, `UBND`, `BHXH`, `100/2019/NĐ-CP`), Kỹ thuật & hệ đo Anh–Mỹ (`inch`, `ft`, `lbs`, `psi`, `mph`, `HP`, `Nm`, `Ø12`, `L/100km`), Đời sống số (`+84...`, `v1.9.2`, `5G`, `4K`, `3D`, `16:9`, `24/7`, email `@`, URL `https://...`, Markdown `**đậm**`/`[link](url)`/`# tiêu đề`, LaTeX cơ bản `\frac`/`\sqrt`/`\alpha`...) và Âm nhạc (`♯`/`♭`/`♮`). Ký tự vô hình (`\u200b`, `\u00ad`) được lọc, lỗi gõ `ưo`/trùng dấu thanh được tự phục hồi kèm cảnh báo, còn chữ ngoài hệ Latin và dòng phân cách (`---`, `...`) được bỏ qua an toàn (chỉ báo lỗi khi bật `PIPER_VI_STRICT=1` / `--strict-vi`). Công thức LaTeX lồng nhiều tầng hoặc bảng phức tạp nên chuẩn hóa trước ở tầng ứng dụng. Cách đọc tiếng Anh là gần đúng, nên nghe thử tên lặp lại nhiều và ghi đè khi cần.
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
cfg = SynthesisConfig(sentence_silence=0.4)
with wave.open(".voices/chapter.wav", "wb") as out:
    voice.synthesize_wav("Mai nghĩ mình nên nghỉ một lát. Ngoài sân, gió vẫn thổi.", out, cfg)

# Với pipeline ghép PCM riêng, mỗi chunk không kèm khoảng nghỉ giữa câu.
for chunk in voice.synthesize("Cô lặng lẽ đứng dậy.", cfg):
    pcm = chunk.audio_int16_bytes
```

- Mặc định dùng `noise_scale=0.85`, `noise_w_scale=0.95`, `length_scale=0.9` để giữ nhịp đọc tự nhiên, biểu cảm và gọn âm. Muốn kiểm tra khả năng tái tạo cùng câu, đặt `noise_scale=0.0` và `noise_w_scale=0.0` (hoặc `--noise-scale 0 --noise-w-scale 0`). Không đảm bảo PCM giống từng byte giữa các nền tảng. Giữ cùng commit, model, môi trường và cách chia đoạn cho cả cuốn.
- Backend tái dựng từ bảng ID của model. Mỗi âm tiết gồm âm đầu nếu có, vần và thanh. Dùng Unicode để tách dấu. Đây là cách tái dựng thử nghiệm, chưa có bộ phiên âm gốc để đối chiếu. Không dùng file JSON eSpeak tiếng Anh đi kèm bản Best. Giữ các cấu hình eSpeak thông thường cho Original và Mix.
- Dấu kết câu và xuống dòng tách lượt tổng hợp. Ưu tiên ngắt ở dấu phẩy sau 25 tiếng; khi câu dài không có dấu phẩy vượt 50 tiếng sẽ lùi về liên từ gần nhất trước khi cắt cứng ở 50 tiếng. Với sách dài, gửi từng đoạn để giới hạn bộ nhớ. Mục từ tự đặt không hợp lệ sẽ báo ValueError. Dùng voice.phonemize(text) để kiểm tra trước.
- Kiểu âm vị này dùng Python. Torch inference và bước chuẩn bị training có dispatch VI, cần bảng ID tương thích qua `--data.phonemes_path` khi chuẩn bị dữ liệu và cache mới khi đổi từ điển. Chưa xác nhận huấn luyện trọn chu kỳ. libpiper C++ trả về null nếu nạp kiểu vietnamese.

## Vận hành truyện dài

Dùng **một worker và một voice cho mỗi cuốn**. Khởi tạo bằng `PiperVoice.load(path, threads=8, lexicon="names.json", strict=False)` nếu có từ điển. Tạo voice mới khi đổi sách hoặc sửa từ điển. Tệp được kiểm tra và chụp lại lúc nạp. Tham số tường minh ưu tiên hơn biến môi trường. CLI có `--lexicon` và `--strict-vi`.

```python
from piper_tts import PiperVoice, SynthesisConfig

voice = PiperVoice.load(".voices/ngoc_huyen_best.onnx")
cfg = SynthesisConfig(sentence_silence=0.4)
with open("chapter.txt", encoding="utf-8-sig") as lines, open("chapter.pcm", "wb") as out:
    for chunk in voice.synthesize_stream(lines, cfg):
        out.write(chunk.audio_int16_bytes)
```

- Đưa từng dòng hoàn chỉnh. `synthesize_stream` thêm khoảng nghỉ giữa các đoạn, còn `synthesize` trả từng đoạn không thêm nghỉ. `phonemize` vẫn trả danh sách. Tránh gom toàn bộ audio hoặc danh sách âm vị trong RAM.
- CLI `-f chapter.wav` ghi tạm cùng thư mục, kiểm tra WAV rồi thay thế khi thành công. Khi dùng `--output-dir`, mỗi file được bảo vệ riêng. Một dòng lỗi không hoàn tác các file trước. PCM, stdout và API ghi vào stream có thể đã gửi một phần khi gặp lỗi. Pipeline chỉ nên công bố chương sau khi đọc hết stream thành công.
- Tách WAV theo chương để tránh trần RIFF 4 GiB (khoảng 27 giờ ở 22.050 Hz mono 16 bit). Backend VI tách `John_Smith` thành hai từ nếu không có mục ghi đè. Từ trên 1.024 ký tự hoặc đoạn vượt 512 ID sẽ báo lỗi; ở chế độ thường, dòng trắng, dòng phân cách (`---`, `...`) và ký tự ngoài hệ Latin được bỏ qua kèm cảnh báo, còn `--strict-vi` sẽ báo lỗi ngay. CLI VI trả mã khác 0 khi toàn bộ đầu vào không tạo ra âm thanh.
- Lưu commit, phiên bản thư viện, SHA-256 của ONNX, JSON, từ điển và cấu hình đọc cùng manifest của pipeline. Trên Mac dùng `git rev-parse HEAD`, `.venv-vi/bin/python -m pip freeze` và `shasum -a 256 .voices/ngoc_huyen_best.onnx{,.json} .voices/names.json` (bỏ tên file cuối nếu không dùng). Nếu đổi phiên bản giữa cuốn, đối chiếu một đoạn cố định trước khi tiếp tục.

### Tốc độ và bộ nhớ

ONNX CPU của giọng Việt tự chọn tối đa 8 luồng theo số CPU khả dụng. Dùng `--threads 0` để ONNX Runtime tự chọn. Khi RAM hạn chế, thử `--no-cpu-arena` hoặc `cpu_mem_arena=False`. So sánh trên máy đích trước khi tăng số worker. Mỗi worker nạp một model riêng. Thiết lập Mac này chạy CPU.

```bash
.venv-vi/bin/python vi/benchmark.py --threads 0,2,4,6,8 --rounds 3 > threads.csv
.venv-vi/bin/python vi/benchmark.py --threads 8 --rounds 5 --input chapter.txt > chapter.csv
.venv-vi/bin/python vi/benchmark.py --threads 8 --rounds 5 --input chapter.txt --no-arena > low-ram.csv
```

Benchmark macOS/Linux dùng tiến trình mới cho từng cấu hình, làm nóng rồi đo cả mã hóa văn bản, ONNX và chuyển PCM. Không ghi file audio, không cộng khoảng nghỉ. `realtime_x` càng lớn càng nhanh. So sánh `p95_line_ms`, `rss_mib` cuối từng lượt và `peak_mib`. Kiểm tra RSS có tiếp tục tăng sau khi đã gặp nhiều độ dài câu hay không. Log cấu hình và hash ở stderr.

### HTTP cục bộ tùy chọn

```bash
.venv-vi/bin/python -m pip install 'Flask>=3,<4'
.venv-vi/bin/python -m piper_tts.http_server -m .voices/ngoc_huyen_best.onnx --single-voice
```

Chỉ dùng Flask development server trên loopback. Khi triển khai production, chạy qua WSGI server (như Gunicorn hoặc Waitress) bằng factory `piper_tts.http_server:create_app_from_env` kết hợp `PIPER_HTTP_MODEL`, `PIPER_API_KEY` (xác thực Bearer token, riêng `GET /health` luôn mở cho healthcheck) sau reverse proxy:

```bash
PIPER_HTTP_MODEL=.voices/ngoc_huyen_best.onnx PIPER_API_KEY=your-secret \
  gunicorn -w 2 -b 127.0.0.1:5000 'piper_tts.http_server:create_app_from_env()'
```

Server hỗ trợ `--single-voice`, `--lexicon`, `--strict-vi`, `--no-normalize` và `--api-key`. Chế độ `--single-voice` khóa model, tắt tải giọng và alignment, không lưu nội dung câu vào `/info`. POST JSON tới `/synthesize` với khóa `text`. Mỗi worker xử lý tuần tự một lượt, bận trả 429, thiếu/sai token trả 401, sai tên giọng trả 404, vượt 4.096 ký tự, 64 KiB request hoặc 32 MiB WAV trả 413. WAV lớn hơn 1 MiB chuyển sang file tạm. Dùng API Python cho chương dài.

## Cập nhật fork và đồng bộ Piper gốc

Để lấy thay đổi **đã tích hợp** từ LouisKien/piper-vi, chạy `git switch main && git pull --ff-only origin main`, sau đó `bash vi/setup.sh` và `.venv-vi/bin/python vi/check.py`. Đừng cài đè bằng `pip install -U piper-tts`.

Mốc upstream ban đầu là [OHF-Voice/piper1-gpl v1.9.2](https://github.com/OHF-Voice/piper1-gpl/tree/d38c23a6bfcd8f35341a01f44136883a622402bd). Khi bảo trì fork, bắt đầu từ cây làm việc sạch. Thêm remote lần đầu và tích hợp trên nhánh riêng.

```bash
git remote get-url upstream || git remote add upstream https://github.com/OHF-Voice/piper1-gpl.git
git remote -v
git fetch upstream --tags
git switch main
git pull --ff-only origin main
git switch -c "sync/piper-$(git rev-parse --short upstream/main)"
git log --oneline HEAD..upstream/main
git merge --no-ff --no-commit upstream/main
```

1. Kiểm tra diff và giải quyết xung đột theo từng hunk. Giữ enum VI trong config, tokenizer và nhánh streaming trong voice, bảo vệ WAV ở CLI, giới hạn HTTP, dispatch Torch/dataset, RAII ở libpiper, `vi/`, test và workflow. Dùng `git merge --abort` nếu cần hủy lần merge đang mở.
2. Chạy setup sạch, cài Flask, chạy `vi/check.py` và benchmark cùng văn bản trước/sau. Dùng môi trường dev riêng theo `.github/workflows/test.yml` để chạy `script/test` và build lại native nếu thay đổi mã C++. Kiểm tra trên macOS arm64, Linux và Windows qua job Ngoc Huyen CPU khi Actions được bật. Nghe đối chiếu đầu, giữa và cuối truyện.
3. Sau khi kiểm tra, ghi SHA upstream vừa tích hợp vào lịch sử merge, commit rồi `git push -u origin HEAD`. Mở PR vào **LouisKien/piper-vi:main**. Giữ merge commit để Git nhận ra tổ tiên chung cho lần đồng bộ tới. Không reset main theo upstream.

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
