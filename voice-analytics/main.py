from analysis.formants import extract_formants
from analysis.spectral import extract_spectral
from analysis.temporal_features import extract_temporal
from analysis.phonetic_comparison import summarize, compare_phonetic
from reporting.feature_store import save_features
from visualization.phonetic_plots import create_phonetic_plots, plot_spectral_comparison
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
    parser.add_argument("--asr", action="store_true")
    parser.add_argument("--asr-model", default=SETTINGS.asr_model)
    parser.add_argument("--asr-device", choices=["cpu", "cuda"], default=SETTINGS.asr_device)
    parser.add_argument("--asr-compute-type", default=SETTINGS.asr_compute_type)
    parser.add_argument("--asr-cpu-threads", type=int, default=SETTINGS.asr_cpu_threads)
    parser.add_argument("--reference-file", type=Path)
    args = parser.parse_args()
    if args.reference_file and not args.asr:
        parser.error("--reference-file requires --asr")
    if args.asr_cpu_threads < 1:
        parser.error("--asr-cpu-threads must be positive")
    return args

def main():
    args = parse_args()
    reference = args.reference_file.read_text(encoding="utf-8-sig") if args.reference_file else None
    if reference is not None:
        from linguistic.normalization import normalize
        if not normalize(reference):
            raise ValueError("Reference contains no words")
    input_path = Path(args.audio)
    output_dir = Path(args.output) if args.output else RESULTS_DIR / input_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    print("[1/7] Loading original audio...")
    native_data = load_audio(input_path)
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

    feature_arrays = {}

    def analyze_branch(name, samples, processing, native, native_sr):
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
        arrays, ceiling = extract_formants(native, native_sr, SETTINGS)
        arrays.update(extract_spectral(samples, sr, native, native_sr, SETTINGS))
        arrays.update(extract_temporal(arrays['log_mel']))
        branch['phonetic'] = summarize(arrays, ceiling, native_sr, branch['neural_vad']['speech_segments'])
        branch['phonetic']['parameters'] = {'analysis_rate_hz': sr, 'window_ms': 25, 'hop_ms': 10, 'mel_bands': 80, 'mfcc_count': 13, 'delta_width': int(arrays['delta_width']), 'formant_time_step': SETTINGS.formant_time_step, 'formant_window_seconds': .025, 'formant_count': 5, 'pre_emphasis_hz': 50}
        branch['artifacts']['phonetic_features'] = save_features(output_dir / name / 'acoustic_features.npz', arrays)
        branch['artifacts']['phonetic_plots'] = create_phonetic_plots(arrays, output_dir / name)
        feature_arrays[name] = arrays
        return branch

    report = {"schema_version": "1.3", "original": analyze_branch(
        "original", original, {"denoising_applied": False}, native_data.samples, native_data.sample_rate),
        "enhanced": None, "comparison": None}
    if args.denoise:
        path = output_dir / "enhanced_deepfilter.wav"
        if path.resolve() == input_path.resolve():
            raise ValueError("Enhanced output must not overwrite the input.")
        enhanced, enhanced_sr = enhance_with_deepfilter(
            input_path=input_path, output_path=path,
            attenuation_limit_db=SETTINGS.deepfilter_attenuation_limit_db)
        enhanced_native = enhanced
        enhanced = resample_signal(enhanced, enhanced_sr, sr)
        report["enhanced"] = analyze_branch("enhanced", enhanced, {
            "denoising_applied": True, "denoiser": "DeepFilterNet",
            "enhanced_audio_path": str(path.resolve())}, enhanced_native, enhanced_sr)
        report["comparison"] = compare_branches(report["original"], report["enhanced"])
        report['phonetic_comparison'] = compare_phonetic(report['original']['phonetic'], report['enhanced']['phonetic'])
        report['phonetic_comparison']['spectral_plot'] = plot_spectral_comparison(feature_arrays['original'], feature_arrays['enhanced'], output_dir / 'spectral_comparison.png')
        report["comparison_notes"] = [
            "Global descriptive differences, not proof of improved SNR.",
            "No sample-level alignment has been verified.",
        ]
    report["comparison_plots"] = create_comparison_plots(report, output_dir)
    save_json_report(report, output_dir / "report.json")
    if args.asr:
        from linguistic.asr import ASR
        from linguistic.asr_comparison import compare
        from reporting.linguistic_report import save_branch
        from visualization.linguistic_plots import timeline
        report["schema_version"] = "2.0.1"
        report["linguistic"] = {"status": "running", "comparison": None}
        save_json_report(report, output_dir / "report.json")
        try:
            engine = ASR(args.asr_model, args.asr_device, args.asr_compute_type,
                         args.asr_cpu_threads, SETTINGS.asr_beam_size)
            signals = {"original": original}
            if args.denoise:
                signals["enhanced"] = enhanced
            transcriptions = {}
            for name, samples in signals.items():
                print(f"Recognizing {name} with {args.asr_model}...")
                asr = engine.transcribe(samples, sr)
                transcriptions[name] = asr
                report[name]["linguistic"] = save_branch(asr, feature_arrays[name], reference, output_dir / name,
                    report[name]["neural_vad"]["speech_segments"],
                    SETTINGS.temporal_overlap_low, SETTINGS.temporal_overlap_high)
                save_json_report(report, output_dir / "report.json")
            if args.denoise:
                report["linguistic"]["comparison"] = compare(transcriptions["original"], transcriptions["enhanced"])
                report["linguistic"]["comparison_plot"] = timeline(transcriptions, output_dir / "asr_comparison.png")
            report["linguistic"]["status"] = "completed"
        except Exception as exc:
            report["linguistic"].update(status="failed", error=str(exc))
            save_json_report(report, output_dir / "report.json")
            raise
        save_json_report(report, output_dir / "report.json")
    print(f"Analysis completed: {output_dir.resolve()}")

if __name__ == "__main__":
    main()
