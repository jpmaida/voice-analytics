import numpy as np
from linguistic.temporal_quality import speech_intervals, quality, speech_mask


def associate(words, arrays, duration, vad_segments=None, low=.5, high=.8):
    intervals = None if vad_segments is None else speech_intervals(vad_segments, duration)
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
            row['duration_seconds']=end-start
            if intervals is not None:
                row['temporal_quality']=quality(start,end,intervals,low,high)
                for key,axis in [('spectral','frame_times'),('formant','formant_times')]:
                    ids=np.asarray(row[key+'_frame_indices'],dtype=int)
                    selected=ids[speech_mask(arrays[axis][ids],intervals)]
                    row[key+'_speech_frame_indices']=selected.tolist()
                    row[key+'_speech_frame_count']=int(selected.size)
                ids=row['spectral_speech_frame_indices']
                row['mfcc_speech_mean']=arrays['mfcc'][:,ids].mean(axis=1).tolist() if ids else None
                ids=np.asarray(row['formant_speech_frame_indices'],dtype=int)
                medians=[]
                for i in range(3):
                    mask=arrays['formant_valid'][i,ids]&arrays['formant_speech_candidate'][ids]
                    vals=arrays['formants'][i,ids][mask]; vals=vals[np.isfinite(vals)]
                    medians.append(float(np.median(vals)) if vals.size else None)
                row['formant_speech_medians_hz']=medians
            else:
                row['temporal_quality']=None
        else:
            row['temporal_quality']=None
        row['voiced_candidate_status']='unavailable: no frame-level voicing in MVP 2.0 feature store'
        out.append(row)
    return dict(words=out,note='Frame-center selection; windows may cross boundaries. Formants are speech candidates, not identified vowels.')
