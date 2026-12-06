def build_summary(audio_info: dict, acoustic: dict, vad: dict, voice_quality: dict) -> dict:
    """Assemble a compact, descriptive summary without clinical conclusions."""
    return {
        "audio": audio_info,
        "timing": {
            "estimated_speech_seconds": vad["estimated_speech_seconds"],
            "estimated_pause_seconds": vad["estimated_pause_seconds"],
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
            "A speech-language pathologist must interpret any concern about a child's speech."
        ]
    }
