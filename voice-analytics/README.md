# Voice Analytics — MVP 1.0

Exploratory Python project for extracting descriptive acoustic features from speech recordings.

## Important scope

This is **not** a clinical or diagnostic tool. It does not determine whether a child has a speech, language, learning, or voice disorder. Its outputs are descriptive measurements that require suitable recording conditions and qualified professional interpretation.

## Requirements

- Python 3.10–3.12 recommended
- A supported audio file (WAV is recommended for the first experiments)
- DeepFilterNet is optional unless `--denoise` is used

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

DeepFilterNet is optional. To enable `--denoise`, install it separately with `pip install deepfilternet`. Depending on your platform, Torch/TorchAudio and native dependencies may require additional setup. The MVP works without denoising.

## Run without denoising

```bash
python main.py samples/voz.wav
```

## Run with DeepFilterNet

```bash
python main.py samples/voz.wav --denoise
```

The first denoising run may download the pretrained model.

## Output

The default output is `results/<input-file-name>/`:

- `report.json`
- `waveform_comparison.png`
- `spectrogram.png`
- `energy_and_pause_threshold.png`
- `enhanced_deepfilter.wav` (only when `--denoise` is enabled)

## Modules

- `audio/loader.py`: loads audio, converts it to mono and resamples it for analysis.
- `audio/denoiser.py`: optional DeepFilterNet enhancement.
- `audio/vad.py`: simple energy-threshold speech/pause segmentation.
- `analysis/acoustic.py`: RMS, pitch (pYIN), ZCR, spectral features and MFCC.
- `analysis/voice_quality.py`: optional Praat/Parselmouth jitter, shimmer and HNR estimates.
- `visualization/plots.py`: waveform, spectrogram and energy plots.
- `reporting/report.py`: JSON serialization.
- `config/settings.py`: central configuration.

## Interpretation cautions

1. The energy-threshold detector is a heuristic, not a robust VAD. Quiet speech, breaths and background noise may be misclassified.
2. Pitch estimates depend on the recording, algorithm and configured F0 range. A child's pitch should not be judged against adult thresholds.
3. Jitter and shimmer are sensitive to recording quality and stable voicing. They are not reliable on every connected-speech sample.
4. MFCCs are general spectral descriptors, not direct measurements of articulation correctness.
5. Do not compare children without a validated protocol and appropriate age-, language-, dialect- and task-specific reference data.
6. Keep the original recording unchanged. Compare original and enhanced outputs before relying on measurements from denoised audio.

## Suggested recording protocol

For early experiments, use a quiet room, a fixed microphone distance, WAV/PCM if possible, no clipping, and record a few seconds of room noise before speech. Obtain appropriate guardian consent and protect children's recordings.
