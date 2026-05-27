from __future__ import annotations

import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


class AudioNormalizationError(RuntimeError):
    pass


def normalize_audio(input_path: str | Path, output_path: str | Path) -> Path:
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "32k",
        "-vn",
        str(output_path),
    ]
    logger.info("Normalizing audio with ffmpeg: %s", input_path)
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise AudioNormalizationError(result.stderr.strip() or "ffmpeg failed")
    return output_path


def get_audio_duration_sec(input_path: str | Path) -> float:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(input_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise AudioNormalizationError(result.stderr.strip() or "ffprobe failed")
    try:
        return float(result.stdout.strip() or 0.0)
    except ValueError as error:
        raise AudioNormalizationError("Could not determine audio duration.") from error
