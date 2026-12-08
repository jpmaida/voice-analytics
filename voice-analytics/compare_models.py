"""Offline comparison of two result directories; never runs inference."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from config.settings import SETTINGS
from linguistic.word_features import associate
from linguistic.normalization import normalize
from linguistic.text_alignment import align


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def tokens(words):
    return [(t,w['index']) for w in words for t in normalize(w['word']).split()]


def compare(a,b,fa,fb):
    ta,tb=tokens(a['words']),tokens(b['words'])
    wa,wb=({w['index']:w for w in x['words']} for x in (a,b))
    qa,qb=({w['word_index']:w for w in x['words']} for x in (fa,fb))
    rows=[]
    for op in align([t for t,_ in ta],[t for t,_ in tb]):
        i,j=op['reference_index'],op['hypothesis_index']
        ia=ta[i][1] if i is not None else None; ib=tb[j][1] if j is not None else None
        x,y=wa.get(ia),wb.get(ib)
        row=dict(operation=op['operation'],a=x,b=y,a_quality=qa.get(ia,{}).get('temporal_quality'),b_quality=qb.get(ib,{}).get('temporal_quality'))
        if x and y:
            row.update(start_delta_seconds=y['start']-x['start'],end_delta_seconds=y['end']-x['end'],score_delta=y['probability']-x['probability'])
        rows.append(row)
    return dict(a_text=a['text'],b_text=b['text'],a_configuration=a['configuration'],b_configuration=b['configuration'],a_versions=a['versions'],b_versions=b['versions'],a_rtf=a['real_time_factor'],b_rtf=b['real_time_factor'],a_inference_seconds=a['inference_seconds'],b_inference_seconds=b['inference_seconds'],alignment=rows,note='A/B alignment is not ground truth; scores are not calibrated across models. Split normalized tokens may share word timestamps.')


def run(a,b,out):
    a,b,out=map(Path,(a,b,out))
    if any(out.resolve()==p.resolve() or p.resolve() in out.resolve().parents for p in (a,b)):
        raise ValueError('Use a separate output directory')
    reports=[read(p/'report.json') for p in (a,b)]
    result={}
    for branch in ('original','enhanced'):
        if not all(r.get(branch) for r in reports): continue
        trans=[]; features=[]; hashes=[]
        for label,p,r in zip(('a','b'),(a,b),reports):
            folder=p/branch; t=read(folder/'transcription.json'); trans.append(t)
            npz=folder/'acoustic_features.npz'; hashes.append(hashlib.sha256(npz.read_bytes()).hexdigest())
            with np.load(npz,allow_pickle=False) as arrays:
                f=associate(t['words'],arrays,t['duration_seconds'],r[branch]['neural_vad']['speech_segments'],SETTINGS.temporal_overlap_low,SETTINGS.temporal_overlap_high)
            features.append(f); write(out/label/branch/'word_features.json',f)
        c=compare(*trans,*features); c['feature_store_sha256']=hashes; c['identical_feature_store_bytes']=hashes[0]==hashes[1]
        c['note']+=' Matching hashes verify stored arrays, not source audio identity.'
        result[branch]=c
    if not result: raise ValueError('No common branches')
    write(out/'model_comparison.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('a'); p.add_argument('b'); p.add_argument('--output',required=True); args=p.parse_args(); run(args.a,args.b,args.output)
