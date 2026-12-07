import numpy as np

class NeuralVAD:
    def __init__(self):
        from silero_vad import load_silero_vad
        self.model = load_silero_vad(onnx=True)

    def detect(self, samples, sr, threshold=.5, min_speech_ms=100, min_silence_ms=250, pad_ms=30):
        import torch
        from silero_vad import get_speech_timestamps
        y = np.asarray(samples, dtype=np.float32)
        if y.ndim != 1 or not len(y) or sr != 16000 or not np.isfinite(y).all():
            raise ValueError('Expected finite nonempty mono audio at 16 kHz')
        def run(pad):
            self.model.reset_states()
            with torch.inference_mode():
                raw = get_speech_timestamps(torch.from_numpy(y), self.model,
                    sampling_rate=sr, threshold=threshold, min_speech_duration_ms=min_speech_ms,
                    min_silence_duration_ms=min_silence_ms, speech_pad_ms=pad, return_seconds=False)
            return [(max(0,int(s['start'])), min(len(y),int(s['end']))) for s in raw]
        def segment(a,b):
            return {'start_seconds':a/sr,'end_seconds':b/sr,'duration_seconds':(b-a)/sr}
        raw = run(0)
        padded = run(pad_ms) if pad_ms else raw
        gaps=[]; cursor=0
        for a,b in raw:
            if not cursor <= a < b <= len(y):
                raise ValueError('Invalid Silero segment boundaries')
            if a>cursor: gaps.append(segment(cursor,a))
            cursor=b
        if cursor<len(y): gaps.append(segment(cursor,len(y)))
        speech=[segment(a,b) for a,b in raw]
        total=sum(s['duration_seconds'] for s in speech)
        non=sum(s['duration_seconds'] for s in gaps)
        return {'method':'silero_onnx','threshold':threshold,'min_speech_ms':min_speech_ms,
                'min_silence_ms':min_silence_ms,'speech_pad_ms':pad_ms,
                'speech_segments':speech,'non_speech_segments':gaps,
                'padded_segments':[segment(a,b) for a,b in padded],
                'estimated_speech_seconds':total,'estimated_non_speech_seconds':non,
                'accounting_error_seconds':len(y)/sr-total-non,
                'note':'Non-speech is not necessarily a reading pause. Padding is excluded from timing metrics.'}
