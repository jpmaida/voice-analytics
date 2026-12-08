from importlib.metadata import version
import time
import numpy as np


class ASR:
    def __init__(self, model, device, compute_type, cpu_threads, beam_size):
        from faster_whisper import WhisperModel
        self.model=WhisperModel(model,device=device,compute_type=compute_type,cpu_threads=cpu_threads,num_workers=1)
        self.config=dict(model=model,device=device,compute_type=compute_type,cpu_threads=cpu_threads,beam_size=beam_size,language='pt',task='transcribe',word_timestamps=True,vad_filter=False,initial_prompt=None,condition_on_previous_text=False,temperature=0.0)
        self.versions={p:version(p) for p in ('faster-whisper','ctranslate2')}

    def transcribe(self,samples,sr):
        if sr!=16000 or samples.ndim!=1 or not np.isfinite(samples).all():
            raise ValueError('ASR requires finite mono 16 kHz audio')
        options={k:v for k,v in self.config.items() if k not in ('model','device','compute_type','cpu_threads')}
        start=time.perf_counter()
        segments,info=self.model.transcribe(np.asarray(samples,dtype=np.float32),**options)
        words=[]; result=[]
        for s in segments:
            indices=[]
            for w in s.words or []:
                indices.append(len(words))
                words.append(dict(index=len(words),word=w.word,start=float(w.start),end=float(w.end),probability=float(w.probability),segment_id=s.id))
            result.append(dict(id=s.id,start=float(s.start),end=float(s.end),text=s.text,avg_logprob=float(s.avg_logprob),no_speech_prob=float(s.no_speech_prob),word_indices=indices))
        elapsed=time.perf_counter()-start
        duration=len(samples)/sr
        return dict(text=''.join(s['text'] for s in result).strip(),words=words,segments=result,configuration=self.config,versions=self.versions,duration_seconds=duration,inference_seconds=elapsed,real_time_factor=elapsed/duration if duration else None,language=info.language,note='Word probabilities and timestamps are model estimates, not calibrated phonetic confidence.')
