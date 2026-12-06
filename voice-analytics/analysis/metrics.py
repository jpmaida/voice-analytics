def build_summary(audio_info: dict, acoustic: dict, vad: dict, voice_quality: dict) -> dict:
    """Assemble a compact, descriptive summary without clinical conclusions."""
    return {
        "audio": audio_info,
        "timing": {
            "estimated_speech_seconds": vad["estimated_speech_seconds"],
            "estimated_pause_seconds": vad["estimated_pause_seconds"],
            "unclassified_seconds": vad["unclassified_seconds"],
            "unclassified_ratio": vad["unclassified_ratio"],
            "accounting_error_seconds": vad["accounting_error_seconds"],
            "speech_segments": vad["speech_segments"],
            "pause_segments": vad["pause_segments"],
            "unclassified_segments": vad["unclassified_segments"],
            "pause_count": vad["pause_count"],
            "estimated_speech_ratio": vad["estimated_speech_ratio"],
            "estimated_pause_ratio": vad["estimated_pause_ratio"],
            "pause_detection_method": vad["method"],
        },
        "acoustic": acoustic,
        "voice_quality": voice_quality,
        "limitations": [
            "This MVP is an exploratory acoustic analysis tool, not a clinical assessment.",
            "Energy-based silence detection may classify quiet speech or breaths as silence.",
            "No age-, language-, dialect- or task-normalized norms are applied.",
            "Clinical interpretation requires a qualified speech-language pathologist."
        ]
    }


def compare_branches(original: dict, enhanced: dict) -> dict:
    """Descriptive differences; not a measure of denoising quality."""
    def flatten(report):
        a, t = report["acoustic"], report["timing"]
        values = {key: a[key] for key in ("rms_global", "peak_amplitude")}
        for key in ("pitch_f0_hz", "zero_crossing_rate", "spectral_centroid_hz"):
            values[key + "_mean"] = a[key]["mean"]
        for key in ("estimated_speech_seconds", "estimated_pause_seconds", "unclassified_seconds", "pause_count"):
            values[key] = t[key]
        values.update({key + "_mean": val["mean"] for key, val in a["mfcc"].items()})
        return values
    left, right = flatten(original), flatten(enhanced)
    return {key: {"original": value, "enhanced": right[key],
                  "delta": right[key] - value if value is not None and right[key] is not None else None}
            for key, value in left.items()}
