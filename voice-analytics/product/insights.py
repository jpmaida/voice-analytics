import json,re
from collections import defaultdict
from linguistic.normalization import normalize
from product.store import Store

def observations(e):
    r=json.loads(e['report']); d=json.loads(e['review']); out=[]
    for i,w in enumerate(r['reference_tokens']):
        v=d.get(f'word-{i}',{})
        if v.get('status')!='divergence': continue
        raw=v.get('observed',''); h=normalize(raw)
        if raw.strip()=='[omissão]': category='Omissão de palavra'
        elif any(w[:m.start()+1]+w[m.start()+2:]==h for m in re.finditer(r'[bcdfgptv][rl]',w)): category='Possível redução de encontro consonantal'
        else: category='Outra divergência de leitura'
        out.append((category,w,raw))
    return out

CATALOG={'Omissão de palavra':'Propor leitura acompanhada, seguindo cada palavra do texto.','Possível redução de encontro consonantal':'Comparar palavras como prato/pato e braço/baço, com leitura guiada.','Outra divergência de leitura':'Revisitar as palavras observadas em uma atividade de leitura guiada.'}
def patterns(evaluations):
    groups=defaultdict(list)
    for e in evaluations:
        for category,w,h in observations(e): groups[category].append((json.loads(e['report'])['audio_sha256'],w,h))
    return [{'category':k,'examples':v,'activities':len({x[0] for x in v}),'suggestion':CATALOG[k]} for k,v in groups.items() if len({x[0] for x in v})>=2]
