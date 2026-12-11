"""Read-only aggregations of teacher-confirmed reading evidence."""
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from product.insights import observations, CATALOG


def instant(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def ordered(rows):
    return sorted(rows, key=lambda e: (instant(e['created']), e['id']))


def confirmed(db, rows):
    seen = set()
    result = []
    for e in reversed(ordered(rows)):
        m = db.metrics(e)
        if m['unresolved'] or m['extra_pending']:
            continue
        r = json.loads(e['report'])
        key = (e['student_id'], r['audio_sha256'])
        if key not in seen:
            seen.add(key)
            result.append(e)
    return ordered(result)


def by_student(rows):
    groups = defaultdict(list)
    for e in ordered(rows):
        groups[e['student_id']].append(e)
    return groups


def categories(rows):
    return Counter(cat for e in rows for cat, _, _ in observations(e))


def collective(db, rows):
    pairs = [v for v in by_student(rows).values() if len(v) >= 2]
    if not pairs:
        return None
    first = [db.metrics(v[0]) for v in pairs]
    last = [db.metrics(v[-1]) for v in pairs]
    return {'n': len(pairs), 'accuracy': [100*sum(m['accuracy'] for m in x)/len(x) for x in (first,last)],
            'wcpm': [sum(m['wcpm'] for m in x)/len(x) for x in (first,last)],
            'improved': sum(b['accuracy'] > a['accuracy'] for a,b in zip(first,last))}


def overdue(students, rows, days, now=None):
    now = now or datetime.now(timezone.utc)
    groups = by_student(rows)
    never, late = [], []
    for s in students:
        if s.get('archived'): continue
        history = groups.get(s['id'], [])
        if not history: never.append(s)
        elif (now-instant(history[-1]['created'])).total_seconds() >= days*86400: late.append(s)
    return never, late


def vocabulary(rows):
    opportunities, errors = Counter(), Counter()
    for e in rows:
        r, d = json.loads(e['report']), json.loads(e['review'])
        for i,w in enumerate(r['reference_tokens']):
            opportunities[w] += 1
            v = d.get(f'word-{i}', {})
            if v.get('status') == 'divergence': errors[w,v['observed']] += 1
    return [(w,h,n,opportunities[w]) for (w,h),n in errors.most_common()]


def activity_positions(rows, tokens):
    # One latest confirmed recording per student; positions, not word strings.
    selected = [v[-1] for v in by_student(rows).values()]
    valid = [e for e in selected if json.loads(e['report'])['reference_tokens'] == tokens]
    counts = [0]*len(tokens)
    for e in valid:
        d = json.loads(e['review'])
        for i in range(len(tokens)):
            counts[i] += d.get(f'word-{i}', {}).get('status') == 'divergence'
    return valid, counts
