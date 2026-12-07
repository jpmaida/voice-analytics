import numpy as np
import librosa
from scipy.signal import welch


def extract_spectral(samples, sr, native, native_sr, settings):
    hop = round(sr * .010)
    win = round(sr * .025)
    nfft = max(512, 2 ** int(np.ceil(np.log2(win))))
    power = np.abs(librosa.stft(samples, n_fft=nfft, hop_length=hop, win_length=win)) ** 2
    mel = librosa.feature.melspectrogram(S=power, sr=sr, n_fft=nfft, n_mels=80)
    logmel = librosa.power_to_db(mel, ref=1., top_db=None)
    freq, psd = welch(native, fs=native_sr, nperseg=min(len(native), max(1,round(native_sr*.04))), scaling='density')
    return dict(frame_times=np.arange(power.shape[1])*hop/sr, stft_power=power,
        stft_frequencies=librosa.fft_frequencies(sr=sr,n_fft=nfft), log_mel=logmel,
        native_psd=psd, native_frequencies=freq)
