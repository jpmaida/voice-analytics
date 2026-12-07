def compare_vads(rms, neural, duration):
    # Exact interval overlap on the same signal; unclassified RMS is separate.
    def overlap(left,right):
        return sum(max(0,min(a['end_seconds'],b['end_seconds'])-max(a['start_seconds'],b['start_seconds'])) for a in left for b in right)
    r=rms['speech_segments']; n=neural['speech_segments']
    both=overlap(r,n); unknown=overlap(rms['unclassified_segments'],n)
    rtime=rms['estimated_speech_seconds']; ntime=neural['estimated_speech_seconds']
    union=rtime+ntime-both
    return {'both_speech_seconds':both,'rms_only_speech_seconds':max(0,rtime-both),
            'silero_only_speech_seconds':max(0,ntime-both),'silero_speech_rms_unclassified_seconds':unknown,
            'speech_iou':both/union if union else None,'duration_seconds':duration,
            'note':'Agreement, not accuracy. No manual reference supplied.'}
