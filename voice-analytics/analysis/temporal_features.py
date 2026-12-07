import numpy as np
import librosa


def extract_temporal(log_mel):
    mfcc = librosa.feature.mfcc(S=log_mel, n_mfcc=13)
    width = min(9, mfcc.shape[1] if mfcc.shape[1]%2 else mfcc.shape[1]-1)
    if width >= 3:
        delta = librosa.feature.delta(mfcc, width=width, order=1)
        delta2 = librosa.feature.delta(mfcc, width=width, order=2)
    else:
        delta = np.full_like(mfcc, np.nan)
        delta2 = np.full_like(mfcc, np.nan)
    return dict(mfcc=mfcc, delta_mfcc=delta, delta_delta_mfcc=delta2,
                combined_features=np.vstack([mfcc,delta,delta2]), delta_width=np.array(width))
