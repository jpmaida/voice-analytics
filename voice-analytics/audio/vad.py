import numpy as np
import librosa

def detect_speech_and_pauses(
    samples: np.ndarray,
    sample_rate: int,
    threshold_dbfs: float = -38.0,
    min_silence_duration_s: float = 0.25,
    min_speech_duration_s: float = 0.10,
    frame_length_ms: int = 30,
    hop_length_ms: int = 10,
) -> dict:
    """Simple RMS-threshold segmentation.

    This is an energy-based estimate, not a robust neural VAD. Quiet speech,
    breaths, and background noise can affect the result.
    """
    frame_length = max(1, int(sample_rate * frame_length_ms / 1000))
    hop_length = max(1, int(sample_rate * hop_length_ms / 1000))

    rms = librosa.feature.rms(
        y=samples,
        frame_length=frame_length,
        hop_length=hop_length,
        center=True
    )[0]

    eps = 1e-10
    rms_dbfs = 20.0 * np.log10(np.maximum(rms, eps))
    active = rms_dbfs >= threshold_dbfs

    # Convert frame labels to contiguous segments.
    times = librosa.frames_to_time(
        np.arange(len(active)),
        sr=sample_rate,
        hop_length=hop_length
    )

    # Each label owns one non-overlapping hop, clipped to the signal.
    keep = np.arange(len(active)) * hop_length < len(samples)
    active, times, rms_dbfs = active[keep], times[keep], rms_dbfs[keep]
    segments = []
    if len(active):
        start_idx = 0
        current = bool(active[0])
        for idx in range(1, len(active)):
            if bool(active[idx]) != current:
                segments.append((current, start_idx, idx - 1))
                start_idx = idx
                current = bool(active[idx])
        segments.append((current, start_idx, len(active) - 1))

    speech_segments = []
    pause_segments = []
    unclassified_segments = []
    for is_speech, start, end in segments:
        start_t = float(times[start])
        end_t = min(len(samples), (end + 1) * hop_length) / sample_rate
        duration = max(0.0, end_t - start_t)
        item = {"start_seconds": start_t, "end_seconds": end_t, "duration_seconds": duration}

        if is_speech and duration + 1e-12 >= min_speech_duration_s:
            speech_segments.append(item)
        elif (not is_speech) and duration + 1e-12 >= min_silence_duration_s:
            pause_segments.append(item)
        else:
            item["energy_state"] = "active" if is_speech else "below_threshold"
            unclassified_segments.append(item)

    speech_time = sum(s["duration_seconds"] for s in speech_segments)
    pause_time = sum(p["duration_seconds"] for p in pause_segments)
    total_time = len(samples) / sample_rate

    unknown_time = sum(s["duration_seconds"] for s in unclassified_segments)
    return {
        "unclassified_segments": unclassified_segments,
        "unclassified_seconds": unknown_time,
        "unclassified_ratio": unknown_time / total_time if total_time else 0.0,
        "accounting_error_seconds": total_time - speech_time - pause_time - unknown_time,
        "method": "rms_threshold",
        "threshold_dbfs": threshold_dbfs,
        "speech_segments": speech_segments,
        "pause_segments": pause_segments,
        "speech_segment_count": len(speech_segments),
        "pause_count": len(pause_segments),
        "estimated_speech_seconds": speech_time,
        "estimated_pause_seconds": pause_time,
        "estimated_speech_ratio": speech_time / total_time if total_time else 0.0,
        "estimated_pause_ratio": pause_time / total_time if total_time else 0.0,
        "frame_times_seconds": times.tolist(),
        "rms_dbfs": rms_dbfs.tolist(),
        "active_frames": active.tolist(),
        "total_duration_seconds": total_time,
    }
