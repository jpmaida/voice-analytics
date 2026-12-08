import numpy as np


def associate(words, arrays, duration):
    out=[]
    for w in words:
        start,end=w['start'],w['end']
        valid=bool(np.isfinite([start,end]).all() and 0<=start<end<=duration+1e-6)
        row=dict(word_index=w['index'],word=w['word'],start=start,end=end,status='available' if valid else 'invalid_timestamp')
        if valid:
            for key,axis in [('spectral','frame_times'),('formant','formant_times')]:
                times=arrays[axis]; idx=np.flatnonzero((times>=start)&(times<end))
                row[key+'_frame_indices']=idx.tolist()
                row[key+'_frame_count']=int(idx.size)
            idx=row['spectral_frame_indices']
            row['mfcc_mean']=arrays['mfcc'][:,idx].mean(axis=1).tolist() if idx else None
            fidx=row['formant_frame_indices']; medians=[]
            for i in range(3):
                mask=arrays['formant_valid'][i,fidx]&arrays['formant_speech_candidate'][fidx]
                vals=arrays['formants'][i,fidx][mask]; vals=vals[np.isfinite(vals)]
                medians.append(float(np.median(vals)) if vals.size else None)
            row['formant_medians_hz']=medians
        out.append(row)
    return dict(words=out,note='Frame-center selection; windows may cross boundaries. Formants are speech candidates, not identified vowels.')
