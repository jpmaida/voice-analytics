import numpy as np
import librosa
from analysis.pitch_sensitivity import analyze_pitch

def extract_acoustic_features(
    samples: np.ndarray,
    sample_rate: int,
    pitch_fmin_hz: float = 65.0,
    pitch_fmax_hz: float = 800.0,
    n_mfcc: int = 13,
    pitch_confidence_threshold: float = 0.80,
    pitch_min_reliable_frames: int = 5,
    pitch_thresholds=(0.0, 0.2, 0.4, 0.6, 0.8, 0.9),
    pitch_min_voiced_fraction: float = 0.2,
) -> dict:
    """Extract descriptive acoustic features from a mono signal.

    These are measurements, not diagnoses or age-normalized scores.
    """
    y = samples.astype(np.float32)
    duration = len(y) / sample_rate
    eps = 1e-10

    rms = librosa.feature.rms(y=y)[0]
    zcr = librosa.feature.zero_crossing_rate(y=y)[0]
    centroid = librosa.feature.spectral_centroid(y=y, sr=sample_rate)[0]
    bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sample_rate)[0]
    rolloff = librosa.feature.spectral_rolloff(y=y, sr=sample_rate)[0]

    mfcc = librosa.feature.mfcc(
        y=y,
        sr=sample_rate,
        n_mfcc=n_mfcc
    )

    # pYIN can be computationally expensive; useful for voiced F0 estimates.
    f0, voiced_flag, voiced_prob = librosa.pyin(
        y,
        fmin=pitch_fmin_hz,
        fmax=pitch_fmax_hz,
        sr=sample_rate,
        frame_length=2048,
        hop_length=256
    )

    mask = np.isfinite(f0) & voiced_flag & (voiced_prob >= pitch_confidence_threshold)
    valid_f0 = f0[mask]
    enough = len(valid_f0) >= pitch_min_reliable_frames
    peak = float(np.max(np.abs(y))) if len(y) else 0.0
    rms_mean = float(np.sqrt(np.mean(np.square(y)))) if len(y) else 0.0

    def summary(values):
        values = np.asarray(values, dtype=float)
        values = values[np.isfinite(values)]
        if not len(values):
            return {"mean": None, "std": None, "min": None, "median": None, "max": None}
        return {
            "mean": float(np.mean(values)),
            "std": float(np.std(values)),
            "min": float(np.min(values)),
            "median": float(np.median(values)),
            "max": float(np.max(values)),
        }

    sensitivity = analyze_pitch(f0, voiced_flag, voiced_prob, sample_rate, 256, duration,
                                pitch_thresholds, pitch_min_reliable_frames, pitch_min_voiced_fraction)
    voiced_count = int(np.sum(voiced_flag & np.isfinite(f0)))
    coverage = len(valid_f0) / voiced_count if voiced_count else 0.0
    return {
        "pitch_sensitivity": sensitivity,
        "duration_seconds": float(duration),
        "peak_amplitude": peak,
        "rms_global": rms_mean,
        "rms_frame": summary(rms),
        "zero_crossing_rate": summary(zcr),
        "spectral_centroid_hz": summary(centroid),
        "spectral_bandwidth_hz": summary(bandwidth),
        "spectral_rolloff_hz": summary(rolloff),
        "pitch_f0_hz": summary(valid_f0 if enough else []),
        "pitch_reliability": {
            "threshold": pitch_confidence_threshold,
            "minimum_frames": pitch_min_reliable_frames,
            "total_frames": len(f0),
            "reliable_frames": len(valid_f0),
            "reliable_ratio": float(np.mean(mask)) if len(mask) else 0.0,
            "status": "insufficient_frames" if not enough else "low_coverage" if coverage < pitch_min_voiced_fraction else "available",
            "fraction_voiced": coverage,
            "voiced_probability_on_estimated_frames": summary(voiced_prob[voiced_flag & np.isfinite(f0)]),
        },
        "pitch_voiced_frame_ratio": float(np.mean(voiced_flag)) if len(voiced_flag) else None,
        "pitch_voiced_probability": summary(voiced_prob),
        "mfcc": {
            f"mfcc_{i+1}": {
                "mean": float(np.mean(mfcc[i])),
                "std": float(np.std(mfcc[i]))
            }
            for i in range(mfcc.shape[0])
        },
        "notes": [
            "Pitch estimates depend on recording quality and pitch search limits.",
            "MFCC and spectral values are descriptive features, not direct measures of articulation.",
            "Do not compare raw values across children without age-, task- and protocol-appropriate reference data."
        ]
    }
