"""Reuse the existing CLIs in isolated temporary directories."""
import os, sys, subprocess, tempfile, json
from pathlib import Path
import io, soundfile as sf
from contextlib import nullcontext

ROOT=Path(__file__).resolve().parents[1]
def analyze(audio,text):
    info=sf.info(io.BytesIO(audio))
    if info.format!='WAV' or not 0<info.duration<=180 or len(audio)>50*1024*1024: raise ValueError('Use WAV de até 3 minutos e 50 MB.')
    py=os.getenv('LEIA_AI_PYTHON',sys.executable)
    mfa=os.getenv('LEIA_MFA','mfa')
    g2p_model = os.getenv(
        'LEIA_MFA_G2P_MODEL',
        'portuguese_brazil_mfa'
    )
    debug_dir = os.getenv('LEIA_DEBUG_DIR')

    if debug_dir:
        base = Path(debug_dir).expanduser().resolve()
        base.mkdir(parents=True, exist_ok=True)

        workspace = nullcontext(
            tempfile.mkdtemp(prefix='leia-', dir=base)
        )
    else:
        workspace = tempfile.TemporaryDirectory(prefix='leia-')

    with workspace as tmp:
        p=Path(tmp); wav=p/'audio.wav'; wav.write_bytes(audio); ref=p/'reference.txt'; ref.write_text(text,encoding='utf-8')
        def run(*args):
            with (p/'pipeline.log').open('a') as log:
                subprocess.run([py,*map(str,args)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1800,env={**os.environ,'MPLBACKEND':'Agg'})
        for model in ('small','large-v2'):
            a=p/'asr'/model; g=p/'g2p'/model; m=p/'mfa'/model
            run('main.py',wav,'--asr','--asr-model',model,'--asr-device','cpu','--asr-compute-type','int8','--asr-cpu-threads','4','--reference-file',ref,'--output',a)
            run('analyze_g2p.py',a,'--output',g)

            alignment_args = [
                'analyze_alignment.py',
                a,
                '--audio', wav,
                '--output', m,
                '--mfa', mfa,
                '--dictionary', os.getenv(
                    'LEIA_MFA_DICTIONARY',
                    'portuguese_brazil_mfa'
                ),
                '--model', os.getenv(
                    'LEIA_MFA_MODEL',
                    'portuguese_mfa'
                )
            ]

            if g2p_model:
                alignment_args.extend([
                    '--g2p-model',
                    g2p_model
                ])

            run(*alignment_args)
            
        run('analyze_education.py','--asr',p/'asr','--g2p',p/'g2p','--mfa',p/'mfa','--audio',wav,'--output',p/'education')
        return json.loads((p/'education/educational_report.json').read_text())
