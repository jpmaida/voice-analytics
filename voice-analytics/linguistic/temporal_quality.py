"""Agreement with VAD, not timestamp accuracy."""
import numpy as np


def speech_intervals(segments, duration):
    intervals=[]
    for s in segments:
        a,b=float(s['start_seconds']),float(s['end_seconds'])
        if not np.isfinite([a,b]).all() or b<a:
            raise ValueError('Invalid VAD interval')
        a,b=max(0,a),min(duration,b)
        if b>a: intervals.append((a,b))
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    return merged


def quality(start,end,intervals,low=.5,high=.8):
    if not 0<=low<=high<=1: raise ValueError('Invalid thresholds')
    parts=[(max(start,a),min(end,b)) for a,b in intervals if min(end,b)>max(start,a)]
    duration=end-start
    speech=min(duration,sum(b-a for a,b in parts)); ratio=speech/duration
    flags=[]
    level='high' if ratio>=high else 'partial' if ratio>=low else 'low'
    if level!='high': flags.append(level+'_speech_overlap')
    if not parts: flags.append('no_speech_overlap')
    else:
        if parts[0][0]-start>1e-6: flags.append('leading_non_speech_overlap')
        if end-parts[-1][1]>1e-6: flags.append('trailing_non_speech_overlap')
        if len(parts)>1: flags.append('internal_non_speech_overlap')
    return dict(speech_overlap_seconds=speech,non_speech_overlap_seconds=max(0,duration-speech),speech_overlap_ratio=ratio,agreement=level,flags=flags,requires_review=bool(flags),speech_intersections=parts)


def speech_mask(times,intervals):
    mask=np.zeros(len(times),dtype=bool)
    for a,b in intervals: mask |= (times>=a)&(times<b)
    return mask
