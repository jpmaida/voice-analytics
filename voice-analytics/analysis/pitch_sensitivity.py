import numpy as np

def analyze_pitch(f0, voiced_flag, voiced_prob, sr, hop, duration, thresholds, minimum_frames, minimum_voiced_fraction):
    base=np.isfinite(f0) & voiced_flag
    n=int(base.sum())
    experiments=[]
    for threshold in thresholds:
        mask=base & (voiced_prob>=threshold) if threshold>0 else base
        values=f0[mask]; count=len(values)
        fraction=count/n if n else 0.0
        stats={k:float(fn(values)) if count else None for k,fn in [('mean',np.mean),('median',np.median),('std',np.std),('min',np.min),('max',np.max)]}
        experiments.append({'threshold':threshold,'accepted_frames':count,'fraction_total':count/len(f0) if len(f0) else 0.0,
            'fraction_voiced':fraction,'f0_hz':stats,'status':'insufficient_frames' if count<minimum_frames else 'low_coverage' if fraction<minimum_voiced_fraction else 'available'})
    def finite(x): return float(x) if np.isfinite(x) else None
    return {'experiments':experiments,'voiced_frames':n,'total_frames':len(f0),'minimum_voiced_fraction':minimum_voiced_fraction,
            'contour':[{'time_seconds':i*hop/sr,'f0_hz':finite(f0[i]),'voiced':bool(voiced_flag[i]),'voiced_probability':finite(voiced_prob[i])} for i in range(len(f0)) if i*hop/sr<duration],
            'note':'Voicing probability is not calibrated F0 accuracy; coverage criterion is experimental.'}
