from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import librosa
import librosa.display

def create_audio_plots(
    original: np.ndarray,
    analysis_audio: np.ndarray,
    sample_rate: int,
    vad: dict,
    output_dir: str | Path
) -> list[str]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    created = []

    # Waveform comparison
    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=False)
    librosa.display.waveshow(original, sr=sample_rate, ax=axes[0])
    axes[0].set_title("Original audio — waveform")
    librosa.display.waveshow(analysis_audio, sr=sample_rate, ax=axes[1])
    axes[1].set_title("Analysis audio — waveform")
    axes[1].set_xlabel("Time (seconds)")
    fig.tight_layout()
    path = output_dir / "waveform_comparison.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    created.append(str(path))

    # Spectrogram of analysis signal
    fig, ax = plt.subplots(figsize=(14, 5))
    stft = np.abs(librosa.stft(analysis_audio))
    db = librosa.amplitude_to_db(stft, ref=np.max)
    img = librosa.display.specshow(
        db, sr=sample_rate, x_axis="time", y_axis="hz",
        ax=ax
    )
    ax.set_title("Analysis audio — spectrogram")
    fig.colorbar(img, ax=ax, format="%+2.0f dB")
    fig.tight_layout()
    path = output_dir / "spectrogram.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    created.append(str(path))

    # RMS and threshold used by the simple pause detector
    times = np.asarray(vad["frame_times_seconds"])
    rms_db = np.asarray(vad["rms_dbfs"])
    fig, ax = plt.subplots(figsize=(14, 4))
    ax.plot(times, rms_db, label="Frame RMS (dBFS)")
    ax.axhline(
        vad["threshold_dbfs"],
        linestyle="--",
        label=f"Threshold ({vad['threshold_dbfs']} dBFS)"
    )
    ax.set_title("Energy-based speech / pause estimate")
    ax.set_xlabel("Time (seconds)")
    ax.set_ylabel("dBFS")
    ax.legend()
    fig.tight_layout()
    path = output_dir / "energy_and_pause_threshold.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    created.append(str(path))

    return created
