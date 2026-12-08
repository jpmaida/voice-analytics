"""Offline MVP 2.1: derive pronunciation hypotheses from existing ASR results."""
import argparse
import json
from pathlib import Path
from linguistic.g2p import G2P
from linguistic.phonological_comparison import compare


def run(source, output, engine, reference=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output == source or source in output.parents:
        raise ValueError('Use a separate output directory')
    results = {}
    for branch in ('original', 'enhanced'):
        folder = source / branch
        path = folder / 'transcription.json'
        if not path.exists():
            continue
        t = json.loads(path.read_text(encoding='utf-8'))
        ref = reference
        alignment = folder / 'text_alignment.json'
        if ref is None and alignment.exists():
            ref = json.loads(alignment.read_text(encoding='utf-8'))['reference']
        result = compare(ref, t['text'], engine)
        result['asr_configuration'] = t.get('configuration')
        results[branch] = result
    if not results:
        raise ValueError('No transcription.json found in original/enhanced')
    report = {'schema_version': '2.1', 'engine_version': engine.version, 'language': 'pt-br', 'mode': 'isolated_word', 'branches': results}
    output.mkdir(parents=True, exist_ok=True)
    (output / 'g2p_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('--output', required=True)
    p.add_argument('--reference-file', type=Path); p.add_argument('--engine', default='espeak-ng')
    args = p.parse_args()
    ref = args.reference_file.read_text(encoding='utf-8') if args.reference_file else None
    run(args.source, args.output, G2P(args.engine), ref)
