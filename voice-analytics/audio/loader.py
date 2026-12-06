from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

@dataclass
class AudioData:
    samples: np.ndarray
    sample_rate: int
    original_sample_rate: int
    channels: int
    duration_seconds: float
    source_path: str

def load_audio(path: str | Path, target_sr: int | None = None) -> AudioData:
    """Load audio, convert to mono float32, optionally resample.

    Keep the original file untouched. This function returns an analysis copy.
    """
    # path = Path(path)
    script_dir = Path(__file__).resolve().parent
    script_dir_parent = script_dir.parent
    path = Path(script_dir_parent / path)  # Hardcoded path for testing purposes
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    samples, sr = sf.read(path, dtype="float32", always_2d=True)
    channels = samples.shape[1]

    # Average channels for this MVP. For stereo recordings, channel-specific
    # analysis can be added later instead of averaging.
    mono = np.mean(samples, axis=1, dtype=np.float32)

    if mono.size == 0:
        raise ValueError("The audio file is empty.")

    if not np.all(np.isfinite(mono)):
        raise ValueError("Audio contains NaN or infinite values.")

    if target_sr and target_sr != sr:
        mono = librosa.resample(
            mono,
            orig_sr=sr,
            target_sr=target_sr
        ).astype(np.float32)
        analysis_sr = target_sr
    else:
        analysis_sr = sr

    duration = len(mono) / analysis_sr

    return AudioData(
        samples=mono,
        sample_rate=analysis_sr,
        original_sample_rate=sr,
        channels=channels,
        duration_seconds=duration,
        source_path=str(path.resolve())
    )

def save_audio(path: str | Path, samples: np.ndarray, sample_rate: int) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, samples, sample_rate)
