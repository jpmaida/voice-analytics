from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLES_DIR = PROJECT_ROOT / "samples"
RESULTS_DIR = PROJECT_ROOT / "results"

@dataclass(frozen=True)
class AudioSettings:
    # Analysis rate. 16 kHz is sufficient for this first acoustic MVP.
    analysis_sample_rate: int = 16_000

    # Frame analysis settings
    frame_length_ms: int = 30
    hop_length_ms: int = 10

    # Energy-based silence detector. This is a heuristic, not a clinical VAD.
    silence_threshold_dbfs: float = -38.0
    min_silence_duration_s: float = 0.25
    min_speech_duration_s: float = 0.10

    # pYIN pitch search range. Keep broad; interpret values relative to age.
    pitch_fmin_hz: float = 65.0
    pitch_fmax_hz: float = 800.0

    pitch_confidence_threshold: float = 0.80
    pitch_min_reliable_frames: int = 5

    neural_threshold: float = 0.5
    neural_min_speech_ms: int = 100
    neural_min_silence_ms: int = 250
    neural_pad_ms: int = 30
    pitch_thresholds: tuple[float, ...] = (0.0, 0.2, 0.4, 0.6, 0.8, 0.9)
    pitch_min_voiced_fraction: float = 0.2

    formant_max_frequency: float = 5500.0
    formant_time_step: float = 0.010

    # Optional denoising settings
    deepfilter_attenuation_limit_db: float | None = 12.0

    temporal_overlap_low: float = 0.5
    temporal_overlap_high: float = 0.8

    asr_model: str = "small"
    asr_device: str = "cpu"
    asr_compute_type: str = "int8"
    asr_cpu_threads: int = 4
    asr_beam_size: int = 5

SETTINGS = AudioSettings()
