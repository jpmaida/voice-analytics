from pathlib import Path
import numpy as np
import librosa

def enhance_with_deepfilter(
    input_path: str | Path,
    output_path: str | Path,
    attenuation_limit_db: float | None = 12.0,
) -> tuple[np.ndarray, int]:
    """Run DeepFilterNet using its official file-loading/resampling helpers.

    DeepFilterNet is optional. If it is not installed, raise a clear error.
    The original recording is never overwritten.
    """
    try:
        from df.enhance import enhance, init_df, load_audio, save_audio
    except ImportError as exc:
        raise RuntimeError(
            "DeepFilterNet is not installed. Install it with "
            "`pip install deepfilternet` in the active environment."
        ) from exc

    script_dir = Path(__file__).resolve().parent
    script_dir_parent = script_dir.parent
    print(input_path)
    input_path = Path(script_dir_parent / input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Load model once for this run. A future service can cache this object.
    model, df_state, _ = init_df()
    model_sr = df_state.sr()

    print(input_path)
    noisy_audio, _metadata = load_audio(str(input_path), sr=model_sr)
    enhanced = enhance(
        model,
        df_state,
        noisy_audio,
        pad=True,
        atten_lim_db=attenuation_limit_db,
    )

    save_audio(str(output_path), enhanced, model_sr)

    # Convert tensor [channels, samples] to mono numpy for downstream analysis.
    enhanced_np = enhanced.detach().cpu().numpy()
    enhanced_np = np.asarray(enhanced_np).squeeze()
    if enhanced_np.ndim == 2:
        enhanced_np = enhanced_np.mean(axis=0)

    return enhanced_np.astype(np.float32), model_sr

def resample_signal(samples: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr:
        return samples.astype(np.float32)
    return librosa.resample(
        samples.astype(np.float32),
        orig_sr=orig_sr,
        target_sr=target_sr
    ).astype(np.float32)
