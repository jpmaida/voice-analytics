from .normalization import normalize
from .text_alignment import align


def evaluate(reference, hypothesis):
    r,h=normalize(reference),normalize(hypothesis)
    def measure(a,b):
        ops=align(a,b)
        counts={k:sum(o['operation']==k for o in ops) for k in ('substitution','deletion','insertion','equal')}
        errors=sum(counts[k] for k in ('substitution','deletion','insertion'))
        return dict(rate=errors/len(a) if a else None, reference_count=len(a), errors=errors, **counts),ops
    wer,ops=measure(r.split(),h.split())
    cer,_=measure(list(r.replace(' ','')),list(h.replace(' ','')))
    return dict(reference=reference,hypothesis=hypothesis,normalized_reference=r,normalized_hypothesis=h,wer=wer,cer=cer,word_alignment=ops, note='Text disagreement, not phonetic error. CER excludes spaces; accents preserved.')
