import argparse
from audio.neural_vad import NeuralVAD
from analysis.vad_comparison import compare_vads
from visualization.comparison_plots import create_comparison_plots
from pathlib import Path

from config.settings import SETTINGS, RESULTS_DIR
from audio.loader import load_audio
from audio.denoiser import enhance_with_deepfilter, resample_signal
from audio.vad import detect_speech_and_pauses
from analysis.acoustic import extract_acoustic_features
from analysis.voice_quality import extract_voice_quality
from analysis.metrics import build_summary, compare_branches
from visualization.plots import create_audio_plots
from reporting.report import save_json_report

def parse_args():
    parser = argparse.ArgumentParser(
        description="Exploratory acoustic Voice Analytics MVP"
    )
    parser.add_argument("audio", help="Path to input audio file")
    parser.add_argument(
        "--denoise",
        action="store_true",
        help="Apply DeepFilterNet before creating the enhanced analysis branch"
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional output directory (default: results/<audio-name>)"
    )
    return parser.parse_args()

def main():
    args = parse_args()
    input_path = Path(args.audio)
    output_dir = Path(args.output) if args.output else RESULTS_DIR / input_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    print("[1/7] Loading original audio...")
    original_data = load_audio(
        input_path,
        target_sr=SETTINGS.analysis_sample_rate
    )
    original = original_data.samples

    sr = SETTINGS.analysis_sample_rate
    audio_info = {
        "source_path": original_data.source_path,
        "original_sample_rate_hz": original_data.original_sample_rate,
        "original_channel_count": original_data.channels,
        "analysis_sample_rate_hz": sr,
    }

    neural = NeuralVAD()

    def analyze_branch(name, samples, processing):
        print(f"Analyzing {name}...")
        vad = detect_speech_and_pauses(
            samples, sr,
            threshold_dbfs=SETTINGS.silence_threshold_dbfs,
            min_silence_duration_s=SETTINGS.min_silence_duration_s,
            min_speech_duration_s=SETTINGS.min_speech_duration_s,
            frame_length_ms=SETTINGS.frame_length_ms,
            hop_length_ms=SETTINGS.hop_length_ms,
        )
        acoustic = extract_acoustic_features(
            samples, sr,
            pitch_fmin_hz=SETTINGS.pitch_fmin_hz,
            pitch_fmax_hz=SETTINGS.pitch_fmax_hz,
            pitch_confidence_threshold=SETTINGS.pitch_confidence_threshold,
            pitch_min_reliable_frames=SETTINGS.pitch_min_reliable_frames,
            pitch_thresholds=SETTINGS.pitch_thresholds,
            pitch_min_voiced_fraction=SETTINGS.pitch_min_voiced_fraction,
        )
        quality = extract_voice_quality(samples, sr)
        info = {**audio_info, "duration_seconds": len(samples) / sr,
                "processing": processing}
        branch = build_summary(info, acoustic, vad, quality)
        branch["neural_vad"] = neural.detect(samples, sr, SETTINGS.neural_threshold,
            SETTINGS.neural_min_speech_ms, SETTINGS.neural_min_silence_ms, SETTINGS.neural_pad_ms)
        branch["vad_comparison"] = compare_vads(branch["timing"], branch["neural_vad"], len(samples)/sr)
        branch["artifacts"] = {"plots": create_audio_plots(
            original=original, analysis_audio=samples, sample_rate=sr,
            vad=vad, output_dir=output_dir / name)}
        return branch

    report = {"schema_version": "1.2", "original": analyze_branch(
        "original", original, {"denoising_applied": False}),
        "enhanced": None, "comparison": None}
    if args.denoise:
        path = output_dir / "enhanced_deepfilter.wav"
        if path.resolve() == input_path.resolve():
            raise ValueError("Enhanced output must not overwrite the input.")
        enhanced, enhanced_sr = enhance_with_deepfilter(
            input_path=input_path, output_path=path,
            attenuation_limit_db=SETTINGS.deepfilter_attenuation_limit_db)
        enhanced = resample_signal(enhanced, enhanced_sr, sr)
        report["enhanced"] = analyze_branch("enhanced", enhanced, {
            "denoising_applied": True, "denoiser": "DeepFilterNet",
            "enhanced_audio_path": str(path.resolve())})
        report["comparison"] = compare_branches(report["original"], report["enhanced"])
        report["comparison_notes"] = [
            "Global descriptive differences, not proof of improved SNR.",
            "No sample-level alignment has been verified.",
        ]
    report["comparison_plots"] = create_comparison_plots(report, output_dir)
    save_json_report(report, output_dir / "report.json")
    print(f"Analysis completed: {output_dir.resolve()}")

if __name__ == "__main__":
    main()
