"""Read MFA JSON interval exports without changing the acoustic feature store."""
import math
from linguistic.normalization import normalize
from linguistic.text_alignment import align


def intervals(data, name, duration):
    tiers = data['tiers']
    matches = [v for k,v in tiers.items() if k.lower() == name or k.lower().endswith(' - '+name)]
    if len(matches) != 1:
        raise ValueError(f'Expected one {name} tier; found {len(matches)}')
    rows = []
    for start,end,label in matches[0]['entries']:
        start,end = float(start),float(end)
        if not (math.isfinite(start) and math.isfinite(end) and 0 <= start < end <= duration + .02):
            raise ValueError(f'Invalid {name} interval: {start}, {end}')
        if rows and start < rows[-1]['end'] - 1e-6:
            raise ValueError(f'Overlapping {name} intervals')
        rows.append(dict(start=start,end=end,label=label))
    return rows


def summarize(data, text, duration):
    words = [r for r in intervals(data,'words',duration) if r['label'].strip() and r['label'] not in ('sil','sp','<eps>')]
    phones = intervals(data,'phones',duration)
    if not words or not phones:
        raise ValueError('Empty alignment')
    ops = align(normalize(text).split(), [normalize(w['label']) for w in words])
    for i,w in enumerate(words):
        w['index'] = i
        w['phone_indices'] = [j for j,p in enumerate(phones) if p['label'].strip() and p['label'] not in ('sil','sp','<eps>') and p['start'] >= w['start']-.001 and p['end'] <= w['end']+.001]
        w['requires_review'] = not w['phone_indices'] or w['label'] in ('<unk>','spn') or any(phones[j]['label'] in ('spn','<unk>') for j in w['phone_indices'])
    return dict(words=words,phones=phones,text_alignment=ops,requires_review=any(w['requires_review'] for w in words) or any(o['operation']!='equal' for o in ops),note='Forced intervals conditional on supplied text; not evidence of correct pronunciation.')
