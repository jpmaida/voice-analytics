from .normalization import normalize
from .text_alignment import align


def compare(reference, hypothesis, engine):
    h = [engine.convert(w) for w in normalize(hypothesis).split()]
    r = None if reference is None else [engine.convert(w) for w in normalize(reference).split()]
    rows = []
    if r is not None:
        for op in align([w['word'] for w in r], [w['word'] for w in h]):
            i, j = op['reference_index'], op['hypothesis_index']
            a = r[i] if i is not None else None
            b = h[j] if j is not None else None
            # Whole-word omissions/insertions are not evidence of individual sound errors.
            units = None
            if a and b and a['units'] is not None and b['units'] is not None:
                units = align(a['units'], b['units'])
            rows.append({**op, 'expected': a, 'hypothesis_pronunciation': b, 'unit_alignment': units,
                         'candidate_sound_differences': [u for u in units or [] if u['operation'] != 'equal']})
    return {'reference': reference, 'hypothesis': hypothesis, 'expected_words': r, 'hypothesis_words': h,
            'word_comparison': rows, 'note': 'Isolated-word generated IPA; stress excluded from unit comparison. Text-derived hypotheses only; not observed speech or measured phoneme errors.'}
