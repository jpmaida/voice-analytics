import numpy as np


def summarize(arrays, ceiling, native_sr, speech_segments):
    times = arrays['formant_times']
    speech = np.zeros(times.shape, dtype=bool)
    for s in speech_segments:
        speech |= (times >= s['start_seconds']) & (times < s['end_seconds'])
    arrays['formant_speech_candidate'] = speech
    result = {}
    for i in range(3):
        v = arrays['formants'][i][arrays['formant_valid'][i] & speech]
        result[f'F{i+1}'] = dict(count=int(v.size), median_hz=float(np.median(v)) if v.size else None)
    return dict(formants=result, formant_ceiling_hz=ceiling, native_sample_rate_hz=native_sr,
                shapes={k:list(v.shape) for k,v in arrays.items()},
                note='Speech-region estimates are exploratory; not identified vowels or validated formants.')


def compare_phonetic(a,b):
    result={}
    for k in ('F1','F2','F3'):
        x,y=a['formants'][k]['median_hz'],b['formants'][k]['median_hz']
        result[k]={'original':x,'enhanced':y,'delta_hz':y-x if x is not None and y is not None else None}
    return dict(formant_medians=result, note='Descriptive only; no frame alignment or phoneme identity verified.')
