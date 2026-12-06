import numpy as np

def extract_voice_quality(samples: np.ndarray, sample_rate: int) -> dict:
    """Optional Praat/Parselmouth voice-quality measures.

    Jitter, shimmer and HNR are only meaningful when the signal contains
    sufficiently stable, periodic voiced segments. They can fail on connected
    speech, noisy recordings, or irregular phonation.
    """
    try:
        import parselmouth
    except ImportError:
        return {
            "available": False,
            "reason": "Install praat-parselmouth to enable this module."
        }

    try:
        sound = parselmouth.Sound(samples.astype(float), sampling_frequency=sample_rate)
        point_process = parselmouth.praat.call(
            sound, "To PointProcess (periodic, cc)", 75, 600
        )

        # Use Praat's conventional local perturbation measures.
        jitter = parselmouth.praat.call(
            point_process, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3
        )
        shimmer = parselmouth.praat.call(
            [sound, point_process], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6
        )
        harmonicity = sound.to_harmonicity_cc(
            time_step=0.01,
            minimum_pitch=75,
            silence_threshold=0.1,
            periods_per_window=1.0
        )
        hnr = parselmouth.praat.call(
            harmonicity, "Get mean", 0, 0
        )

        return {
            "available": True,
            "scope": "full_recording",
            "exploratory": True,
            "jitter_local": float(jitter) if np.isfinite(jitter) else None,
            "shimmer_local": float(shimmer) if np.isfinite(shimmer) else None,
            "hnr_db": float(hnr) if np.isfinite(hnr) else None,
            "interpretation_warning": (
                "Computed on the full recording. Connected speech, pauses and phonetic transitions may limit reliability. "
                "Prefer stable sustained vowels for perturbation measures. These values require suitable "
                "voiced material and professional interpretation; they are not "
                "diagnostic scores."
            )
        }
    except Exception as exc:
        return {
            "available": False,
            "reason": f"Praat could not estimate stable voice-quality measures: {exc}"
        }
