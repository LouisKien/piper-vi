"""Piper main script."""

import argparse
import itertools
import logging
import os
import shutil
import sys
import tempfile
import time
import wave
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from pathvalidate import sanitize_filename

from . import AudioChunk, PiperVoice, SynthesisConfig
from .audio_playback import AudioPlayer
from .config import PhonemeType
from .voice import _with_sentence_silence

_FILE = Path(__file__)
_LOGGER = logging.getLogger(_FILE.stem)


def _get_version() -> str:
    """Get the version of the installed piper-tts package."""
    try:
        return version("piper-tts")
    except PackageNotFoundError:
        return "unknown"


@contextmanager
def _atomic_wav(target: Path, require_audio: bool) -> Iterator[wave.Wave_write]:
    """Publish complete WAVs only. Never reopen a live temp on Windows."""
    if target.exists() and not target.is_file():
        raise ValueError("Expected a regular output file. Use - for stdout.")
    tmp = tempfile.NamedTemporaryFile(dir=target.parent, suffix=".wav.tmp", delete=False)
    path = Path(tmp.name)
    try:
        with tmp, wave.open(tmp, "wb") as writer:
            yield writer
            if require_audio and not writer.getnframes():
                raise ValueError("Empty audio, output not replaced")
        with wave.open(str(path), "rb") as reader:
            if reader.getnframes():
                reader.setpos(reader.getnframes() - 1)
                if not reader.readframes(1):
                    raise ValueError("Truncated WAV, output not replaced")
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)


def main() -> None:
    """Run piper text-to-speech engine."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-V", "--version", action="version", version=f"piper {_get_version()}"
    )
    parser.add_argument("--threads", type=int, help="ONNX CPU threads (0 = runtime default)")
    parser.add_argument("--no-cpu-arena", action="store_true", help="Reduce CPU memory retention")
    parser.add_argument("--lexicon", type=Path, help="Vietnamese JSON pronunciation dictionary")
    parser.add_argument("--strict-vi", default=None, action="store_true")
    parser.add_argument("-m", "--model", required=True, help="Path to Onnx model file")
    parser.add_argument("-c", "--config", help="Path to model config file")
    parser.add_argument(
        "-i",
        "--input-file",
        "--input_file",
        action="append",
        help="Paths to input text files",
    )
    parser.add_argument(
        "-f",
        "--output-file",
        "--output_file",
        help=(
            "Path to output WAV file, or - to write WAV to stdout. "
            "With no output option, play audio with ffplay if available "
            "or write output.wav."
        ),
    )
    parser.add_argument(
        "-d",
        "--output-dir",
        "--output_dir",
        help="Write one WAV file per input line to this directory",
    )
    parser.add_argument(
        "--output-dir-naming",
        choices=("timestamp", "text"),
        default="timestamp",
        help="Naming scheme for WAV files in output directory (default: timestamp)",
    )
    parser.add_argument(
        "--output-raw",
        "--output_raw",
        action="store_true",
        help="Stream raw audio to stdout",
    )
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
    parser.add_argument(
        "--volume", type=float, default=1.0, help="Volume multiplier (default: 1.0)"
    )
    parser.add_argument(
        "--no-normalize", action="store_true", help="Don't normalize audio"
    )
    #
    parser.add_argument(
        "--data-dir",
        "--data_dir",
        action="append",
        help=(
            "Data directory to check for voice models; may be repeated "
            "(default: current directory)"
        ),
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
    args, unknown_args = parser.parse_known_args()
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)

    if not args.data_dir:
        # Not a default of the argument: "append" would add to it, so the
        # current directory would always come first.
        args.data_dir = [str(Path.cwd())]

    _LOGGER.debug(args)

    if args.input_file:
        # Input text from file(s)
        def lines() -> Iterable[str]:
            for input_path in args.input_file:
                _LOGGER.debug("Reading text from %s", input_path)
                with open(input_path, "r", encoding="utf-8-sig") as input_file:
                    for line in input_file:
                        line = line.strip()
                        if line:
                            yield line

    else:
        # Input text from args or stdin
        texts: Iterable[str]
        if unknown_args and unknown_args[0] == "--":
            unknown_args = unknown_args[1:]
        if unknown_args:
            texts = [" ".join(unknown_args)]
        else:
            texts = sys.stdin

        def lines() -> Iterable[str]:
            for line in texts:
                line = line.strip()
                if line:
                    yield line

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

    # Load voice
    _LOGGER.debug("Loading voice: '%s'", model_path)
    voice = PiperVoice.load(
        model_path,
        config_path=args.config,
        threads=args.threads,
        cpu_mem_arena=not args.no_cpu_arena,
        lexicon=args.lexicon,
        strict=args.strict_vi,
        use_cuda=args.cuda,
        download_dir=args.extra_models_dir,
    )
    syn_config = SynthesisConfig(
        speaker_id=args.speaker,
        length_scale=args.length_scale,
        noise_scale=args.noise_scale,
        noise_w_scale=args.noise_w_scale,
        normalize_audio=(not args.no_normalize),
        volume=args.volume,
        sentence_silence=args.sentence_silence,
    )

    require_audio = getattr(voice.config, "phoneme_type", None) == PhonemeType.VIETNAMESE
    wav_file: wave.Wave_write

    def audio_chunks() -> Iterable[AudioChunk]:
        def chunks() -> Iterable[AudioChunk]:
            for number, line in enumerate(lines(), 1):
                try:
                    yield from voice.synthesize(line, syn_config)
                except ValueError as exc:
                    raise ValueError(f"Input record {number}: {exc}") from exc

        found = False
        for chunk in _with_sentence_silence(chunks(), syn_config):
            found = True
            yield chunk
        if require_audio and not found:
            raise ValueError("Input produced no audio")

    def lines_to_wav() -> None:
        # Include a header even when streaming individual sentences.
        wav_file.setframerate(voice.config.sample_rate)
        wav_file.setsampwidth(2)
        wav_file.setnchannels(1)
        for audio_chunk in audio_chunks():
            pcm = audio_chunk.audio_int16_bytes
            if wav_file.getnframes() * 2 + len(pcm) > 0xFFFFFFFF - 36:
                raise ValueError("WAV exceeds RIFF limit. Split into chapters or use --output-raw")
            wav_file.writeframes(pcm)

    if args.output_raw:
        # Write raw audio to stdout as its produced
        for audio_chunk in audio_chunks():
            sys.stdout.buffer.write(audio_chunk.audio_int16_bytes)
            sys.stdout.buffer.flush()
    elif args.output_dir:
        # Write multiple WAV files to a directory, one per line
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        last_timestamp = 0

        written = False
        for line in lines():
            chunks = iter(voice.synthesize(line, syn_config))
            first = next(chunks, None)
            if first is None:
                if require_audio:
                    continue
            if args.output_dir_naming == "text":
                # WAV file is named after input text (may overwrite).
                # Leave room for .wav in the 255 byte limit of file names.
                text = sanitize_filename(line.strip(), max_len=255 - len(".wav"))
                wav_path = output_dir / f"{text}.wav"
            else:
                # WAV file is named with a unique timestamp. The clock can
                # return the same value for two lines (on Windows it ticks
                # every ~16 ms), so never reuse or go below the last one.
                last_timestamp = max(time.monotonic_ns(), last_timestamp + 1)
                wav_path = output_dir / f"{last_timestamp}.wav"

            with _atomic_wav(wav_path, require_audio) as wav_file:
                wav_file.setframerate(voice.config.sample_rate)
                wav_file.setsampwidth(2)
                wav_file.setnchannels(1)
                if first is not None:
                    for audio_chunk in _with_sentence_silence(
                        itertools.chain([first], chunks), syn_config
                    ):
                        pcm = audio_chunk.audio_int16_bytes
                        if wav_file.getnframes() * 2 + len(pcm) > 0xFFFFFFFF - 36:
                            raise ValueError(
                                "WAV exceeds RIFF limit. Split into chapters or use --output-raw"
                            )
                        wav_file.writeframes(pcm)

            written = True
            _LOGGER.info("Wrote %s", wav_path)
        if require_audio and not written:
            raise ValueError("Input produced no audio")
    else:
        if args.output_file == "-":
            # Write WAV file to stdout
            with tempfile.NamedTemporaryFile("wb+", suffix=".wav") as temp_wav_file:
                wav_file = wave.open(temp_wav_file, "wb")
                with wav_file:
                    lines_to_wav()

                temp_wav_file.seek(0)
                shutil.copyfileobj(temp_wav_file, sys.stdout.buffer)
        elif (not args.output_file) and AudioPlayer.is_available():
            # Play audio using ffplay
            with AudioPlayer(voice.config.sample_rate) as player:
                for audio_chunk in audio_chunks():
                    player.play(audio_chunk.audio_int16_bytes)
        else:
            # Write to WAV file
            if not args.output_file:
                _LOGGER.warning(
                    "Audio playback is not available (ffplay). Writing audio to output.wav."
                )
                args.output_file = "output.wav"

            with _atomic_wav(Path(args.output_file), require_audio) as wav_file:
                lines_to_wav()


# -----------------------------------------------------------------------------

if __name__ == "__main__":
    main()
