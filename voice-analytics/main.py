import argparse
from pathlib import Path

from config.settings import SETTINGS, RESULTS_DIR
from audio.loader import load_audio, save_audio
from audio.denoiser import enhance_with_deepfilter, resample_signal
from audio.vad import detect_speech_and_pauses
from analysis.acoustic import extract_acoustic_features
from analysis.voice_quality import extract_voice_quality
from analysis.metrics import build_summary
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

    analysis_audio = original.copy()
    processing = {"denoising_applied": False}

    if args.denoise:
        print("[2/7] Running DeepFilterNet (first run may download model)...")
        enhanced, enhanced_sr = enhance_with_deepfilter(
            input_path=input_path,
            output_path=output_dir / "enhanced_deepfilter.wav",
            attenuation_limit_db=SETTINGS.deepfilter_attenuation_limit_db
        )
        analysis_audio = resample_signal(
            enhanced, enhanced_sr, SETTINGS.analysis_sample_rate
        )
        processing["denoising_applied"] = True
        processing["denoiser"] = "DeepFilterNet"
        processing["enhanced_audio_path"] = str(
            (output_dir / "enhanced_deepfilter.wav").resolve()
        )
    else:
        print("[2/7] Denoising skipped; using original audio for analysis.")

    print("[3/7] Detecting speech and pauses...")
    vad = detect_speech_and_pauses(
        analysis_audio,
        SETTINGS.analysis_sample_rate,
        threshold_dbfs=SETTINGS.silence_threshold_dbfs,
        min_silence_duration_s=SETTINGS.min_silence_duration_s,
        min_speech_duration_s=SETTINGS.min_speech_duration_s,
        frame_length_ms=SETTINGS.frame_length_ms,
        hop_length_ms=SETTINGS.hop_length_ms
    )

    print("[4/7] Extracting acoustic features (pYIN may take a little while)...")
    acoustic = extract_acoustic_features(
        analysis_audio,
        SETTINGS.analysis_sample_rate,
        pitch_fmin_hz=SETTINGS.pitch_fmin_hz,
        pitch_fmax_hz=SETTINGS.pitch_fmax_hz
    )

    print("[5/7] Estimating optional voice-quality measures...")
    voice_quality = extract_voice_quality(
        analysis_audio,
        SETTINGS.analysis_sample_rate
    )

    print("[6/7] Creating visualizations...")
    plots = create_audio_plots(
        original=original,
        analysis_audio=analysis_audio,
        sample_rate=SETTINGS.analysis_sample_rate,
        vad=vad,
        output_dir=output_dir
    )

    audio_info = {
        "source_path": original_data.source_path,
        "duration_seconds": original_data.duration_seconds,
        "original_sample_rate_hz": original_data.original_sample_rate,
        "analysis_sample_rate_hz": original_data.sample_rate,
        "original_channel_count": original_data.channels,
        "processing": processing
    }

    report = build_summary(audio_info, acoustic, vad, voice_quality)
    report["artifacts"] = {
        "plots": plots,
        "report_json": str((output_dir / "report.json").resolve())
    }

    print("[7/7] Saving JSON report...")
    save_json_report(report, output_dir / "report.json")

    print("\nAnalysis completed.")
    print(f"Output directory: {output_dir.resolve()}")
    print(f"Estimated pauses: {vad['pause_count']}")
    print(f"Estimated speech time: {vad['estimated_speech_seconds']:.2f}s")
    print(f"Estimated pause time: {vad['estimated_pause_seconds']:.2f}s")
    print(f"Mean estimated F0: {acoustic['pitch_f0_hz']['mean']} Hz")

if __name__ == "__main__":
    main()
