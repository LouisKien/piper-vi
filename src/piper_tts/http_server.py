"""Flask web server with HTTP API for Piper."""

import argparse
import hmac
import json
import logging
import os
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.request import urlopen

from flask import Flask, Response, abort, render_template, request, send_file

from . import PiperVoice, SynthesisConfig
from .download_voices import VOICES_JSON, download_voice
from .voice import _with_sentence_silence

_LOGGER = logging.getLogger()


def build_arg_parser() -> argparse.ArgumentParser:
    """Build argument parser for the HTTP server."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1", help="HTTP server host")
    parser.add_argument("--port", type=int, default=5000, help="HTTP server port")
    #
    parser.add_argument("-m", "--model", required=True, help="Path to Onnx model file")
    #
    parser.add_argument("-s", "--speaker", type=int, help="Id of speaker (default: 0)")
    parser.add_argument(
        "--length-scale", "--length_scale", type=float, help="Phoneme length"
    )
    parser.add_argument(
        "--noise-scale", "--noise_scale", type=float, help="Generator noise"
    )
    parser.add_argument(
        "--noise-w-scale",
        "--noise_w_scale",
        "--noise-w",
        "--noise_w",
        type=float,
        help="Phoneme width noise",
    )
    #
    parser.add_argument("--cuda", action="store_true", help="Use GPU")
    #
    parser.add_argument(
        "--sentence-silence",
        "--sentence_silence",
        type=float,
        default=0.0,
        help="Seconds of silence after each sentence",
    )
    #
    parser.add_argument(
        "--data-dir",
        "--data_dir",
        action="append",
        help=(
            "Data directory to check for downloaded models; may be repeated "
            "(default: current directory)"
        ),
    )
    parser.add_argument(
        "--download-dir",
        "--download_dir",
        help="Path to download voices (default: first data dir)",
    )
    parser.add_argument(
        "--extra-models-dir",
        "--extra_models_dir",
        help=(
            "Directory for extra models that voices download, like the Chinese "
            "g2pW model (default: current directory)"
        ),
    )
    #
    parser.add_argument(
        "--debug", action="store_true", help="Print DEBUG messages to console"
    )
    parser.add_argument("--single-voice", action="store_true", help="Disable switching and downloads")
    parser.add_argument("--threads", type=int, help="ONNX intra-op threads")
    parser.add_argument("--no-cpu-arena", action="store_true")
    parser.add_argument("--no-normalize", action="store_true", help="Don't normalize audio")
    parser.add_argument("--lexicon", type=Path, help="Vietnamese JSON pronunciation dictionary")
    parser.add_argument("--strict-vi", default=None, action="store_true")
    parser.add_argument(
        "--api-key",
        default=None,
        help="Optional Bearer token required on API routes (or set PIPER_API_KEY)",
    )
    return parser


def create_app(args: argparse.Namespace) -> Flask:
    """Create a configured Flask WSGI application."""
    api_key: Optional[str] = args.api_key if args.api_key is not None else os.getenv("PIPER_API_KEY")

    if not args.data_dir:
        # Not a default of the argument: "append" would add to it, so the
        # current directory would always come first.
        args.data_dir = [str(Path.cwd())]

    _LOGGER.debug(args)

    if not args.download_dir:
        # Download voices to first data directory if not specified
        args.download_dir = args.data_dir[0]

    download_dir = Path(args.download_dir)

    # Download voice if file doesn't exist
    model_path = Path(args.model)
    if not model_path.is_file():
        # Look in data directories
        voice_name = args.model
        for data_dir in args.data_dir:
            maybe_model_path = Path(data_dir) / f"{voice_name}.onnx"
            _LOGGER.debug("Checking '%s'", maybe_model_path)
            if maybe_model_path.is_file():
                model_path = maybe_model_path
                break

    if not model_path.is_file():
        raise ValueError(
            f"Unable to find voice: {model_path} (use piper_tts.download_voices)"
        )

    default_model_id = model_path.stem

    # Load voice
    default_voice = PiperVoice.load(
        model_path,
        use_cuda=args.cuda,
        threads=args.threads,
        cpu_mem_arena=not args.no_cpu_arena,
        lexicon=args.lexicon,
        strict=args.strict_vi,
        include_alignments=not args.single_voice,
        download_dir=args.extra_models_dir,
    )
    loaded_voices: Dict[str, PiperVoice] = {default_model_id: default_voice}

    # Create web server.
    # Images live in the "img" directory and are served under "/img".
    app = Flask(__name__, static_folder="img", static_url_path="/img")

    app.config["MAX_CONTENT_LENGTH"] = 65536
    synthesis_lock = threading.Lock()

    @app.before_request
    def _require_api_key() -> None:
        if not api_key or request.path == "/health":
            return
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or not hmac.compare_digest(auth[7:], api_key):
            abort(401, "Unauthorized")

    # Info about the most recently synthesized utterance (for the web page).
    last_synthesis: Dict[str, Any] = {}

    @app.route("/", methods=["GET"])
    def app_index() -> str:
        """Web page for testing a voice in the browser."""
        return render_template("index.html")

    @app.route("/health", methods=["GET"])
    def app_health() -> Dict[str, Any]:
        """Health check that does no work, so clients can poll it cheaply.

        Outputs a JSON object with the format:
        { "status": "healthy" }
        """
        return {"status": "healthy"}

    def voice_defaults(voice: PiperVoice) -> Dict[str, Any]:
        """Default synthesis settings for a voice.

        The voice config supplies the defaults; command-line arguments override
        them.
        """
        return {
            "speaker_id": (
                args.speaker
                if args.speaker is not None
                else voice.config.default_speaker_id
            ),
            "length_scale": (
                args.length_scale
                if args.length_scale is not None
                else voice.config.length_scale
            ),
            "noise_scale": (
                args.noise_scale
                if args.noise_scale is not None
                else voice.config.noise_scale
            ),
            "noise_w_scale": (
                args.noise_w_scale
                if args.noise_w_scale is not None
                else voice.config.noise_w_scale
            ),
            "sentence_silence": args.sentence_silence,
        }

    def voice_speakers(voice: PiperVoice) -> List[Dict[str, Any]]:
        """Speakers of a voice, ordered by id.

        Speakers that the voice does not name get a numbered placeholder.
        """
        speaker_names: Dict[int, str] = {
            speaker_id: speaker
            for speaker, speaker_id in voice.config.speaker_id_map.items()
        }
        return [
            {
                "id": speaker_id,
                "name": speaker_names.get(speaker_id, f"Speaker {speaker_id}"),
            }
            for speaker_id in range(voice.config.num_speakers)
        ]

    @app.route("/info", methods=["GET"])
    def app_info() -> Dict[str, Any]:
        """Info about the current voice and most recently synthesized utterance.

        Outputs a JSON object with the format:
        {
          "voice": {
            "name": "<voice name>",
            "language": "<espeak voice/alphabet>",
            "num_speakers": <number of speakers>,
            "speakers": [
              { "id": <speaker id>, "name": "<speaker name>" },
              ...
            ],
            "defaults": {                      (settings used when none are given)
              "speaker_id": <speaker id>,
              "length_scale": <length scale>,
              "noise_scale": <noise scale>,
              "noise_w_scale": <noise w scale>,
              "sentence_silence": <seconds of silence between sentences>
            }
          },
          "last": {                            (null until something is synthesized)
            "text": "<synthesized text>",
            "synthesize_seconds": <wall-clock synthesis time>,
            "phonemes": ["<phoneme>", ...],
            "alignments": [
              { "phoneme": "<phoneme>", "seconds": <duration> },
              ...
            ]
          }
        }
        """
        return {
            "voice": {
                "name": default_model_id,
                "language": default_voice.config.espeak_voice,
                "num_speakers": default_voice.config.num_speakers,
                "speakers": voice_speakers(default_voice),
                "defaults": voice_defaults(default_voice),
            },
            "last": last_synthesis or None,
        }

    @app.route("/voices", methods=["GET"])
    def app_voices() -> Dict[str, Any]:
        """List downloaded voices.

        Outputs a JSON object with the format:
        {
          "<voice name>": { <voice config> },
          ...
        }

        for each voice in your data directories.
        """
        voices_dict: Dict[str, Any] = {}
        config_paths: List[Path] = [Path(f"{model_path}.json")]

        for data_dir in ([] if args.single_voice else args.data_dir):
            for onnx_path in Path(data_dir).glob("*.onnx"):
                config_path = Path(f"{onnx_path}.json")
                if config_path.exists():
                    config_paths.append(config_path)

        for config_path in config_paths:
            model_id = config_path.name.removesuffix(".onnx.json")
            if model_id in voices_dict:
                continue

            with open(config_path, "r", encoding="utf-8") as config_file:
                voices_dict[model_id] = json.load(config_file)

        return voices_dict

    @app.route("/all-voices", methods=["GET"])
    def app_all_voices() -> Dict[str, Any]:
        """List all Piper voices.

        Outputs voices.json from the piper-voices repo on HuggingFace.
        See: https://huggingface.co/rhasspy/piper-voices
        """
        if args.single_voice:
            abort(403)
        with urlopen(VOICES_JSON, timeout=15) as response:
            return json.load(response)

    @app.route("/download", methods=["POST"])
    def app_download() -> str:
        """Download a voice.

        Downloads the .onnx and .onnx.json file from piper-voices repo on HuggingFace.
        See: https://huggingface.co/rhasspy/piper-voices

        Expects a JSON object with the format:
        {
          "voice": "<voice name>",   (required)
          "force_redownload": false  (optional)
        }

        Returns the name of the voice.
        Voice format must be <language>-<name>-<quality> like "en_US-lessac-medium".
        """
        if args.single_voice:
            abort(403)
        try:
            data = json.loads(request.data)
        except (ValueError, TypeError) as exc:
            abort(400, str(exc))
        if not isinstance(data, dict):
            abort(400, "Expected a JSON object")
        model_id = data.get("voice")
        if not isinstance(model_id, str) or not model_id or any(c in model_id for c in ("/", "\\", ":", "\0")):
            abort(400, "Invalid voice ID")

        force_redownload = data.get("force_redownload", False)
        return download_voice(model_id, download_dir, force_redownload=force_redownload)

    @app.route("/synthesize", methods=["POST"])
    def app_synthesize() -> Response:
        """Synthesize audio from text.

        Expects a JSON object with the format:
        {
          "text": "Text to speak.",      (required)
          "voice": "<voice name>",       (optional)
          "speaker": "<speaker name>",   (optional)
          "speaker_id": <speaker id>,    (optional, overrides speaker)
          "length_scale": 1.0,           (optional)
          "noise_scale": 0.667,          (optional)
          "noise_w_scale": 0.8,          (optional)
          "sentence_silence": 0.0        (optional, seconds)
        }

        Anything left out falls back to the command-line arguments, and then to
        the voice config. See /info for the defaults of the current voice.
        """
        if not synthesis_lock.acquire(blocking=False):  # pylint: disable=consider-using-with
            abort(429, "Voice busy")
        try:
            return render_audio()
        except (ValueError, TypeError, OverflowError) as exc:
            abort(400, str(exc))
        finally:
            synthesis_lock.release()

    def render_audio() -> Response:
        nonlocal last_synthesis
        data = json.loads(request.data)
        if not isinstance(data, dict) or not isinstance(data.get("text"), str):
            abort(400, "Expected a text string")
        text = data["text"].strip()
        if len(text) > 4096:
            abort(413, "Send at most 4096 characters per request")
        if not text:
            raise ValueError("No text provided")

        _LOGGER.debug(data)

        model_id = data.get("voice", default_model_id)
        if not isinstance(model_id, str) or not model_id or any(c in model_id for c in ("/", "\\", ":", "\0")):
            abort(400, "Invalid voice ID")
        if args.single_voice and model_id != default_model_id:
            abort(404, "Voice not loaded")
        voice = loaded_voices.get(model_id)
        if voice is None:
            for data_dir in args.data_dir:
                maybe_model_path = Path(data_dir) / f"{model_id}.onnx"
                if maybe_model_path.is_file():
                    _LOGGER.debug("Loading voice %s", model_id)
                    # Retain the default and at most one other session.
                    for key in list(loaded_voices):
                        if key != default_model_id:
                            del loaded_voices[key]
                    voice = PiperVoice.load(
                        maybe_model_path,
                        use_cuda=args.cuda,
                        threads=args.threads,
                        cpu_mem_arena=not args.no_cpu_arena,
                        lexicon=args.lexicon,
                        strict=args.strict_vi,
                        include_alignments=True,
                        download_dir=args.extra_models_dir,
                    )
                    loaded_voices[model_id] = voice
                    break

        if voice is None:
            abort(404, "Unknown voice")
        assert voice is not None

        defaults = voice_defaults(voice)

        speaker_id: Optional[int] = data.get("speaker_id")
        if speaker_id is not None:
            speaker_id = int(speaker_id)
        elif voice.config.num_speakers > 1:
            speaker = data.get("speaker")
            if speaker:
                speaker_id = voice.config.speaker_id_map.get(speaker)
                if speaker_id is None:
                    _LOGGER.warning(
                        "Speaker not found: '%s' in %s",
                        speaker,
                        voice.config.speaker_id_map.keys(),
                    )

            if speaker_id is None:
                speaker_id = defaults["speaker_id"]

        if (speaker_id is not None) and not 0 <= speaker_id < voice.config.num_speakers:
            _LOGGER.warning(
                "Speaker id out of range: %s (voice has %s speaker(s))",
                speaker_id,
                voice.config.num_speakers,
            )
            speaker_id = 0

        length_scale = float(data.get("length_scale", defaults["length_scale"]))
        noise_scale = float(data.get("noise_scale", defaults["noise_scale"]))
        noise_w_scale = float(data.get("noise_w_scale", defaults["noise_w_scale"]))
        sentence_silence = float(
            data.get("sentence_silence", defaults["sentence_silence"])
        )

        if not (0.25 <= length_scale <= 3 and
                0 <= noise_scale <= 2 and
                0 <= noise_w_scale <= 2 and
                0 <= sentence_silence <= 5):
            abort(400, "Invalid synthesis settings")

        syn_config = SynthesisConfig(
            speaker_id=speaker_id,
            length_scale=length_scale,
            noise_scale=noise_scale,
            noise_w_scale=noise_w_scale,
            normalize_audio=not args.no_normalize,
            sentence_silence=sentence_silence,
        )

        _LOGGER.debug("Synthesizing text: '%s' with config=%s", text, syn_config)
        phonemes: List[str] = []
        alignments: List[Dict[str, Any]] = []
        start_time = time.monotonic()
        wav_io = tempfile.SpooledTemporaryFile(  # pylint: disable=consider-using-with
            max_size=1024 * 1024, mode="w+b"
        )
        try:
            wav_file: wave.Wave_write = wave.open(wav_io, "wb")
            with wav_file:
                # Set up front so that text without speech still gives a valid WAV
                wav_file.setframerate(voice.config.sample_rate)
                wav_file.setsampwidth(2)
                wav_file.setnchannels(1)
                for audio_chunk in _with_sentence_silence(
                    voice.synthesize(text, syn_config, include_alignments=not args.single_voice),
                    syn_config,
                ):
                    pcm = audio_chunk.audio_int16_bytes
                    if wav_io.tell() + len(pcm) > 32 * 1024 * 1024:
                        abort(413, "Split this request into smaller phrases")
                    wav_file.writeframes(pcm)
                    if args.single_voice:
                        continue

                    # Collect phonemes/alignments for the web page
                    phonemes.extend(audio_chunk.phonemes)
                    for alignment in audio_chunk.phoneme_alignments or []:
                        alignments.append(
                            {
                                "phoneme": alignment.phoneme,
                                "seconds": alignment.num_samples
                                / audio_chunk.sample_rate,
                            }
                        )

            synthesize_seconds = time.monotonic() - start_time
            length = wav_io.tell()
            if length <= 44:
                abort(422, "No audio produced")
            last_synthesis = {
                "text": "" if args.single_voice else text,
                "synthesize_seconds": synthesize_seconds,
                "phonemes": phonemes,
                "alignments": alignments,
            }

            wav_io.seek(0)
            response = send_file(wav_io, mimetype="audio/wav", conditional=False)
            response.content_length = length
            response.cache_control.no_store = True
            return response  # the WSGI file wrapper owns the spool
        except BaseException:
            wav_io.close()
            raise

    return app


def create_app_from_env() -> Flask:
    """WSGI entrypoint configured via PIPER_HTTP_* environment variables."""
    model = os.getenv("PIPER_HTTP_MODEL")
    if not model:
        raise ValueError("PIPER_HTTP_MODEL environment variable is required")
    argv = ["-m", model]
    if os.getenv("PIPER_HTTP_SINGLE_VOICE", "1") == "1":
        argv.append("--single-voice")
    if threads := os.getenv("PIPER_HTTP_THREADS"):
        argv.extend(["--threads", threads])
    if os.getenv("PIPER_HTTP_NO_CPU_ARENA") == "1":
        argv.append("--no-cpu-arena")
    if os.getenv("PIPER_HTTP_NO_NORMALIZE") == "1":
        argv.append("--no-normalize")
    if lexicon := os.getenv("PIPER_VI_LEXICON"):
        argv.extend(["--lexicon", lexicon])
    if os.getenv("PIPER_VI_STRICT") == "1":
        argv.append("--strict-vi")
    args = build_arg_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)
    return create_app(args)


def main() -> None:
    """Run HTTP server."""
    args = build_arg_parser().parse_args()
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)
    app = create_app(args)
    app.run(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
