import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def create_phonetic_plots(a, directory):
    directory.mkdir(parents=True, exist_ok=True)
    paths=[]
    def save(fig,name):
        path=directory/name
        fig.tight_layout(); fig.savefig(path,dpi=140); plt.close(fig); paths.append(str(path.resolve()))
    t=a['formant_times']; f=a['formants']; valid=a['formant_valid'] & a['formant_speech_candidate'][None,:]
    fig,ax=plt.subplots()
    for i in range(3): ax.scatter(t[valid[i]],f[i,valid[i]],s=5,label=f'F{i+1}')
    ax.set(xlabel='Seconds',ylabel='Hz',title='Candidate formants in speech regions'); ax.legend(); save(fig,'formant_contour.png')
    fig,ax=plt.subplots(); m=valid[0]&valid[1]; ax.scatter(f[1,m],f[0,m],s=8,alpha=.5); ax.invert_xaxis(); ax.invert_yaxis(); ax.set(xlabel='F2 (Hz)',ylabel='F1 (Hz)',title='Unlabelled formant pairs (not identified vowels)'); save(fig,'vowel_space.png')
    fig,ax=plt.subplots(); im=ax.pcolormesh(a['frame_times'],np.arange(80),a['log_mel'],shading='auto'); fig.colorbar(im,ax=ax,label='dB re 1'); ax.set(xlabel='Seconds',ylabel='Mel band'); save(fig,'mel_spectrogram.png')
    fig,axes=plt.subplots(3,1,sharex=True)
    for ax,k in zip(axes,['mfcc','delta_mfcc','delta_delta_mfcc']):
        im=ax.pcolormesh(a['frame_times'],np.arange(13),a[k],shading='auto'); fig.colorbar(im,ax=ax); ax.set_ylabel(k)
    axes[-1].set_xlabel('Seconds'); save(fig,'mfcc_features.png')
    return paths


def plot_spectral_comparison(a,b,path):
    fig,ax=plt.subplots()
    for data,label in [(a,'Original'),(b,'Enhanced')]:
        ax.plot(data['native_frequencies'],10*np.log10(np.maximum(data['native_psd'],1e-20)),label=label)
    ax.set(xlabel='Hz',ylabel='PSD (dB re 1 unit²/Hz)',title='Native-rate Welch PSD — whole recording'); ax.legend(); fig.tight_layout(); fig.savefig(path,dpi=140); plt.close(fig)
    return str(path.resolve())
