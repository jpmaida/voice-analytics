"""Run MFA separately from the Python environment; compare reference and ASR hypotheses."""
import argparse,json,subprocess,tempfile,hashlib
from pathlib import Path
import soundfile as sf
import numpy as np
from scipy.signal import resample_poly
from math import gcd
from linguistic.normalization import normalize
from linguistic.forced_alignment import summarize


def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,d): p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def run(args):
    source=Path(args.source).resolve(); out=Path(args.output).resolve()
    if out.exists(): raise ValueError('Use a new output directory')
    out.mkdir(parents=True)
    report = dict(
        schema_version='3.0',
        status='running',
        dictionary=args.dictionary,
        acoustic_model=args.model,
        g2p_model=args.g2p_model,
        branches={}
    )
    try:
        report['mfa_version']=subprocess.check_output([args.mfa,'version'],text=True).strip()
        for branch in ('original','enhanced'):
            folder=source/branch
            if not (folder/'transcription.json').exists(): continue
            audio=Path(args.audio) if branch=='original' else source/'enhanced_deepfilter.wav'
            samples,sr=sf.read(audio,dtype='float32',always_2d=True)
            samples=samples.mean(axis=1); duration=len(samples)/sr
            if not len(samples) or not np.isfinite(samples).all(): raise ValueError('Invalid audio')
            g=gcd(sr,16000); signal=resample_poly(samples,16000//g,sr//g) if sr!=16000 else samples
            t=read(folder/'transcription.json'); texts={'hypothesis':t['text']}
            ref=Path(args.reference_file).read_text(encoding='utf-8') if args.reference_file else (read(folder/'text_alignment.json')['reference'] if (folder/'text_alignment.json').exists() else None)
            if ref: texts['reference']=ref
            b=dict(audio_sha256=hashlib.sha256(audio.read_bytes()).hexdigest(),duration_seconds=duration,alignments={})
            report['branches'][branch]=b
            for kind,text in texts.items():
                normalized=normalize(text)
                if not normalized: raise ValueError('Empty alignment text')
                dest=out/branch/kind; dest.mkdir(parents=True)
                with tempfile.TemporaryDirectory(prefix='mvp30-') as tmp:
                    corpus=Path(tmp)/'corpus'; corpus.mkdir(); exported=Path(tmp)/'aligned'
                    sf.write(corpus/'reading.wav',signal,16000,subtype='PCM_16')
                    (corpus/'reading.lab').write_text(normalized+'\n',encoding='utf-8')
                    
                    cmd = [
                        args.mfa,
                        'align',
                        str(corpus),
                        args.dictionary,
                        args.model,
                        str(exported),
                        '--output_format', 'json',
                        '--clean',
                        '--single_speaker',
                        '--num_jobs', '1'
                    ]

                    if args.g2p_model:
                        cmd.extend([
                            '--g2p_model_path',
                            args.g2p_model
                        ])
                    
                    with (dest/'mfa.log').open('w',encoding='utf-8') as log:
                        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
                    files=list(exported.rglob('reading.json'))
                    if len(files)!=1: raise ValueError(f'Expected one reading.json; found {len(files)}; see {dest}/mfa.log')
                    data=read(files[0]); write(dest/'mfa_alignment.json',data)
                    result=summarize(data,normalized,duration); result['text']=text
                    write(dest/'alignment.json',result)
                    b['alignments'][kind]=dict(path=str((dest/'alignment.json').relative_to(out)),word_count=len(result['words']),phone_count=len(result['phones']),requires_review=result['requires_review'])
                write(out/'report.json',report)
        if not report['branches']: raise ValueError('No ASR branches found')
        report['status']='completed'
    except Exception as exc:
        report.update(status='failed',error=str(exc)); raise
    finally: write(out/'report.json',report)

if __name__ == '__main__':

    p = argparse.ArgumentParser(description=__doc__)

    p.add_argument('source')
    p.add_argument('--audio', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--reference-file')

    p.add_argument('--mfa', default='mfa')

    p.add_argument(
        '--dictionary',
        default='portuguese_brazil_mfa'
    )

    p.add_argument(
        '--model',
        default='portuguese_mfa'
    )

    p.add_argument(
        '--g2p-model',
        default=None
    )

    run(p.parse_args())