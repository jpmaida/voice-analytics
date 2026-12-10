"""Offline educational indicators; no inference and no clinical classifications."""
import json, hashlib, re, math
from pathlib import Path
from collections import Counter
from linguistic.normalization import normalize
from difflib import SequenceMatcher
from linguistic.temporal_quality import speech_intervals, quality

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def select_words(aligned, transcription, duration, vad):
    """Keep token positions; never substitute an unverified timestamp."""
    tokens = normalize(transcription['text']).split()
    words = aligned['words']
    if [normalize(w['label']) for w in words] != tokens:
        raise ValueError('Sequência de palavras incompatível')
    previous = 0.0
    for w in words:
        a, b = w['start'], w['end']
        if not (math.isfinite(a) and math.isfinite(b) and
                0 <= a < min(b,duration) and b <= duration + .001 and a >= previous - 1e-6):
            raise ValueError('Intervalos inválidos ou sobrepostos')
        previous = b
    asr = transcription.get('words', [])
    exact = [normalize(w['word']) for w in asr] == tokens
    speech = speech_intervals(vad, duration)
    # Require an exact one-to-one token mapping and non-overlapping ASR intervals.
    valid = exact
    previous = 0.0
    if exact:
        for w in asr:
            a, b = w.get('start'), w.get('end')
            if not (isinstance(a, (int, float)) and isinstance(b, (int, float))
                    and math.isfinite(a) and math.isfinite(b)
                    and 0 <= a <= b <= duration + .001 and a >= previous - 1e-6):
                valid = False
                break
            previous = b
    result = []
    for i, w in enumerate(words):
        item = dict(w)
        if not w.get('requires_review', True) and w.get('phone_indices'):
            item.update(timing_source='mfa', start=w['start'], end=min(duration,w['end']))
        else:
            item.update(timing_source='unavailable', start=None, end=None,
                        phone_indices=[], requires_review=True)
            if valid:
                a, b = asr[i]['start'], min(duration, asr[i]['end'])
                if b > a:
                    q = quality(a,b,speech)
                    if q['agreement']=='high' and 'internal_non_speech_overlap' not in q['flags']:
                        item.update(timing_source='asr', start=a, end=b, temporal_quality=q)
        result.append(item)
    return result


def review_interval(words, duration):
    available = [w for w in words if w.get('start') is not None and w.get('end') is not None]
    if not available:
        return None, 'unavailable'
    source = 'mfa' if all(w.get('timing_source','mfa')=='mfa' for w in available) and len(available)==len(words) else 'asr'
    return [max(0,min(w['start'] for w in available)-.2), min(duration,max(w['end'] for w in available)+.2)], source


def build(asr_root, mfa_root, audio, g2p_root=None):
    asr_root, mfa_root = Path(asr_root), Path(mfa_root)
    audio = Path(audio)
    sha = digest(audio)
    models = {}
    reference = None
    duration = None
    for model in ('small', 'large-v2'):
        a, m = asr_root/model, mfa_root/model
        ar, mr = read(a/'report.json'), read(m/'report.json')
        if mr['status'] != 'completed' or ar['linguistic']['status'] != 'completed':
            raise ValueError('Experimento incompleto: '+model)
        b = mr['branches']['original']
        if b['audio_sha256'] != sha:
            raise ValueError('Áudio diferente daquele usado no MFA: '+model)
        t = read(a/'original/transcription.json')
        ta = read(a/'original/text_alignment.json')
        if reference is not None and reference != ta['reference']:
            raise ValueError('Referências diferentes entre modelos')
        reference = ta['reference']
        current_duration = float(b['duration_seconds'])
        if duration is not None and abs(duration-current_duration) > .02:
            raise ValueError('Durações diferentes entre modelos')
        duration = current_duration
        if not math.isfinite(duration) or duration <= 0 or abs(duration-t['duration_seconds']) > .02:
            raise ValueError('Duração incompatível')
        if normalize(t['text']) != ta['normalized_hypothesis']:
            raise ValueError('Transcrição incompatível')

        aligned = read(m / 'original/hypothesis/alignment.json')
        words = aligned['words']

        expected_tokens = normalize(t['text']).split()

        aligned_tokens = [
            normalize(w['label'])
            for w in words
        ]

        requires_review = aligned['requires_review']
        tokens_match = expected_tokens == aligned_tokens

        if not tokens_match:

            matcher = SequenceMatcher(
                None,
                expected_tokens,
                aligned_tokens,
                autojunk=False
            )

            differences = []

            for tag, i1, i2, j1, j2 in matcher.get_opcodes():

                if tag == 'equal':
                    continue

                differences.append({
                    'operation': tag,
                    'asr_indices': [i1, i2],
                    'mfa_indices': [j1, j2],
                    'asr_tokens': expected_tokens[i1:i2],
                    'mfa_tokens': aligned_tokens[j1:j2]
                })

            diagnostic = {
                'model': model,
                'requires_review': requires_review,
                'tokens_match': tokens_match,
                'asr_word_count': len(expected_tokens),
                'mfa_word_count': len(aligned_tokens),
                'asr_tokens': expected_tokens,
                'mfa_tokens': aligned_tokens,
                'differences': differences
            }

            diagnostic_path = m / 'alignment_diagnostic.json'

            diagnostic_path.write_text(
                json.dumps(
                    diagnostic,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding='utf-8'
            )

            raise ValueError(
                f'Alinhamento de hipótese incompatível: {model}. '
                f'requires_review={requires_review}; '
                f'tokens_match={tokens_match}; '
                f'ASR={len(expected_tokens)} palavras; '
                f'MFA={len(aligned_tokens)} palavras. '
                f'Diagnóstico: {diagnostic_path}'
            )

        vad = ar['original']['neural_vad']['speech_segments']
        words = select_words(aligned, t, duration, vad)
        ops = ta['word_alignment']
        counts = Counter(o['operation'] for o in ops)
        span = words[-1]['end']-words[0]['start'] if words and all(w['timing_source']=='mfa' for w in words) else None
        n = len(normalize(reference).split())
        if not n: raise ValueError('Referência vazia')
        g2p = None
        if g2p_root:
            g2p = read(Path(g2p_root)/model/'g2p_report.json')['branches']['original']
            if normalize(g2p['reference']) != normalize(reference) or normalize(g2p['hypothesis']) != normalize(t['text']):
                raise ValueError('G2P incompatível')
        models[model] = dict(text=t['text'], operations=ops, words=words, counts=dict(counts),
            agreement=counts['equal']/n, reading_seconds=span,
            recognized_wpm=60*len(words)/span if span else None,
            matched_wpm=60*counts['equal']/span if span else None,
            recording_wpm=60*len(words)/duration, recording_matched_wpm=60*counts['equal']/duration,
            g2p=g2p, vad=ar['original']['neural_vad']['speech_segments'])
    tokens = normalize(reference).split()
    occurrences = []
    for i, token in enumerate(tokens):
        hypotheses, intervals, sounds = {}, [], {}
        technical_review = False
        for name, model in models.items():
            op = next(o for o in model['operations'] if o['reference_index']==i)
            hypotheses[name] = op['hypothesis']
            j = op['hypothesis_index']
            if j is not None:
                w = model['words'][j]; intervals.append(w)
                technical_review |= w['timing_source'] != 'mfa'
            if model['g2p']:
                sounds[name] = [x['candidate_sound_differences'] for x in model['g2p']['word_comparison'] if x['reference_index']==i]
        if technical_review or any(h != token for h in hypotheses.values()):
            interval, source = review_interval(intervals, duration)
            occurrences.append(dict(id=f'word-{i}',kind='word',reference_index=i,expected=token,hypotheses=hypotheses,
                interval=interval, timing_source=source, technical_review=technical_review,
                sound_candidates=sounds))
    for name, model in models.items():
        for k,o in enumerate(model['operations']):
            if o['operation']=='insertion':
                j=o['hypothesis_index']; w=model['words'][j]
                interval, source = review_interval([w], duration)
                occurrences.append(dict(id=f'{name}-insertion-{k}',kind='insertion',reference_index=None,expected=None,
                    hypotheses={name:o['hypothesis']},interval=interval,timing_source=source,technical_review=source!='mfa',sound_candidates={}))
    # Punctuation is recovered from the original reference, not ASR punctuation.
    matches=list(re.finditer(r'[^\W_]+',reference,re.UNICODE))
    punctuation={i:reference[x.end():matches[i+1].start()] for i,x in enumerate(matches[:-1])} if [normalize(x.group()) for x in matches]==tokens else {}
    primary=models['large-v2']; pauses=[]
    for left,right in zip(primary['operations'],primary['operations'][1:]):
        i,j=left['hypothesis_index'],right['hypothesis_index']
        if i is None or j is None or j!=i+1: continue
        w,v=primary['words'][i],primary['words'][j]
        if w['timing_source']!='mfa' or v['timing_source']!='mfa': continue
        gap=v['start']-w['end']
        if gap < .15: continue
        ri,rj=left['reference_index'],right['reference_index']
        punct=bool(ri is not None and rj==ri+1 and re.search(r'[,;:.!?]',punctuation.get(ri,'')))
        pauses.append(dict(after=w['label'],before=v['label'],start=w['end'],end=v['start'],seconds=gap,punctuation_compatible=punct))
    behavior=[]
    for name,model in models.items():
        ts=normalize(model['text']).split()
        for i in range(1,len(ts)):
            if ts[i]==ts[i-1]: behavior.append(dict(model=name,kind='adjacent_repetition_candidate',word=ts[i],index=i))
    return dict(schema_version='4.0',reference=reference,reference_tokens=tokens,audio_sha256=sha,duration_seconds=duration,
        models=models,occurrences=occurrences,pauses=pauses,behavior_candidates=behavior,
        alignment_quality={name:dict(Counter(w['timing_source'] for w in model['words'])) for name,model in models.items()},
        pauses_partial=any(w['timing_source']!='mfa' for w in primary['words']),
        behavior_limit='Hesitações e autocorreções não avaliadas; ASR pode suprimir eventos.',
        difficulty_patterns='Não avaliado: uma atividade não estabelece recorrência.',
        review={},note='Hipóteses de modelos, não avaliação validada. Áudio original; pausas MFA >= 150 ms (regra exploratória).')


def reviewed_metrics(report, decisions):
    # Only explicit human reviews count; agreement is never confirmation.
    values=[decisions.get(f'word-{i}','pending') for i in range(len(report['reference_tokens']))]
    correct=values.count('correct'); wrong=values.count('divergence'); n=len(values)
    return dict(correct=correct,incorrect=wrong,unresolved=n-correct-wrong,
        accuracy=correct/n if correct+wrong==n else None,
        wcpm=60*correct/report['duration_seconds'] if correct+wrong==n else None)
