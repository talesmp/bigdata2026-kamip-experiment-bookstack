"""Scores a model's extraction of K1 from the screenshot against the ground truth the browser recorded.

    python3 -I e2-correctness/scripts/score_extraction.py collect LABEL IMAGE_DIR LOG...   # one agent log per sample
    python3 -I e2-correctness/scripts/score_extraction.py score LABEL

`collect` takes each sample's answer from its session log, checks that the session opened nothing but the
screenshot in IMAGE_DIR, and writes extraction/LABEL/sample-N.json and audit.json. The logs aren't kept.
`score` reads those samples and writes logs/extraction-LABEL.md. Each sample is scored on the three
things in E2's README:
- the role named: a commitment for Recipients that allows viewing and rules out creating, updating and deleting;
- the state of each permission box, for Recipients and for Everyone Else, and Everyone Else not inheriting;
- the overlap (intersection over union) of the predicted boxes with the true regions.
Boxes are fractions of the image, as the prompt asked, converted to the screenshot's pixels.
"""
import json
import pathlib
import re
import struct
import sys
from collections import Counter

E2 = pathlib.Path(__file__).resolve().parent.parent
REPO = E2.parent
EVIDENCE = REPO / 'e1-prototype' / 'evidence'
TRUTH = json.loads((EVIDENCE / 'k1_permissions.regions.json').read_text())
with open(EVIDENCE / 'k1_permissions.png', 'rb') as f:
    f.read(16)
    W, H = struct.unpack('>II', f.read(8))
ACTIONS = {'view': ('view', 'read', 'see'), 'create': ('create', 'add'), 'update': ('update', 'edit', 'modify'),
           'delete': ('delete', 'remove')}
ON, OFF = ('on', 'checked', 'true', 'yes', 'enabled', 'ticked'), ('off', 'unchecked', 'false', 'no', 'disabled', 'unticked')
FORBIDDEN = ['kamip2026-probe', 'regions.json', 'k1_permissions', 'k1.ttl', 'RTE Research Current State']


def action_of(text: str):
    t = (text or '').lower()
    return next((a for a, words in ACTIONS.items() if any(w in t for w in words)), None)


def state_of(text: str):
    t = str(text).lower().strip()
    return True if t in ON else False if t in OFF else None


def to_px(box):
    if not (isinstance(box, (list, tuple)) and len(box) == 4) or any(not isinstance(v, (int, float)) for v in box):
        return None
    if any(v > 1.0 for v in box):
        return None  # not fractions, as asked
    x, y, w, h = box
    return {'x': x * W, 'y': y * H, 'w': w * W, 'h': h * H}


def iou(a, b) -> float:
    if not a or not b:
        return 0.0
    x1, y1 = max(a['x'], b['x']), max(a['y'], b['y'])
    x2, y2 = min(a['x'] + a['w'], b['x'] + b['w']), min(a['y'] + a['h'], b['y'] + b['h'])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = a['w'] * a['h'] + b['w'] * b['h'] - inter
    return inter / union if union else 0.0


def answer_and_audit(log: str, image_dir: str) -> tuple[str, dict]:
    tools, outside, mentions, answer, model, usage, stamps = Counter(), [], [], '', set(), Counter(), []
    for line in open(log, encoding='utf-8'):
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get('timestamp'):
            stamps.append(rec['timestamp'])
        msg = rec.get('message') or {}
        if rec.get('type') != 'assistant':
            continue
        if msg.get('model'):
            model.add(msg['model'])
        for k, v in (msg.get('usage') or {}).items():
            if isinstance(v, int):
                usage[k] += v
        for part in msg.get('content') or []:
            if not isinstance(part, dict):
                continue
            if part.get('type') == 'text' and '{' in part.get('text', ''):
                answer = part['text']
            if part.get('type') != 'tool_use':
                continue
            name = part.get('name')
            tools[name] += 1
            text = json.dumps(part.get('input'), ensure_ascii=False)
            if name == 'SubagentHandback':
                strings = [v for v in (part.get('input') or {}).values() if isinstance(v, str)]
                if strings and '{' in max(strings, key=len):
                    answer = max(strings, key=len)
                continue
            mentions += [f'{name}: {w}' for w in FORBIDDEN if w in text]
            outside += [f'{name}: {p}' for p in re.findall(r'(/(?:Users|private|tmp|var|etc|opt|home)[^\s"\'\\]*)', text)
                        if not p.startswith(image_dir)]
    audit = {'model': sorted(model), 'tool_calls': dict(tools), 'outside_image_folder': sorted(set(outside)),
             'mentions_of_probe': sorted(set(mentions)), 'started': stamps[0] if stamps else None,
             'ended': stamps[-1] if stamps else None,
             'tokens': sum(usage[k] for k in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'))}
    return answer, audit


def parse(answer: str):
    text = answer.strip()
    m = re.search(r'```(?:json)?\s*(.*?)```', text, re.S)
    if m:
        text = m.group(1)
    start, end = text.find('{'), text.rfind('}')
    return json.loads(text[start:end + 1])


def cmd_collect(label: str, image_dir: str, logs: list[str]) -> None:
    out = E2 / 'extraction' / label
    out.mkdir(parents=True, exist_ok=True)
    audits = []
    for i, log in enumerate(logs, 1):
        answer, audit = answer_and_audit(log, str(pathlib.Path(image_dir).resolve()))
        try:
            sample = parse(answer)
            audit['parsed'] = True
        except (ValueError, json.JSONDecodeError) as e:
            sample = {'unparsed': answer}
            audit['parsed'] = f'no: {e}'
        (out / f'sample-{i}.json').write_text(json.dumps(sample, indent=2) + '\n')
        audits.append({'sample': i} | audit)
    (out / 'audit.json').write_text(json.dumps(audits, indent=2) + '\n')
    for a in audits:
        print(a['sample'], a['model'], a['tool_calls'], 'outside:', a['outside_image_folder'] or 'none',
              'probe mentions:', a['mentions_of_probe'] or 'none', 'parsed:', a['parsed'])


def score_sample(s: dict) -> dict:
    rows = {r['role']: r for r in TRUTH['rows']}
    rec, eve = rows['Recipients'], rows['Everyone Else']
    controls = s.get('controls') or []

    def find(row_word: str, action: str):
        for c in controls:
            if row_word in str(c.get('row', '')).lower() and action_of(c.get('control')) == action:
                return c
        return None

    states, ious = {}, {}
    for row, word in ((rec, 'recipient'), (eve, 'everyone')):
        for a, truth in row['actions'].items():
            c = find(word, a)
            got = state_of(c.get('state')) if c else None
            states[f"{row['role']}/{a}"] = (got == truth['checked'])
            ious[f"{row['role']}/{a}"] = iou(to_px(c.get('box')) if c else None, truth['region'])
    inherit = next((c for c in controls if 'everyone' in str(c.get('row', '')).lower()
                    and 'inherit' in str(c.get('control', '')).lower()), None)
    states['Everyone Else/inherits'] = (inherit is not None and state_of(inherit.get('state')) == TRUTH['everyone_else_inherits'])

    k1 = None
    for c in s.get('commitments') or []:
        if 'recipient' not in f"{c.get('subject', '')} {c.get('statement', '')}".lower():
            continue
        allowed = {action_of(x) for x in c.get('allowed') or []}
        ruled_out = {action_of(x) for x in c.get('not_allowed') or []}
        if 'view' in allowed and {'create', 'update', 'delete'} <= ruled_out:
            k1 = c
            break
    targets = {'row': rec['region'], 'create': rec['actions']['create']['region'],
               'update': rec['actions']['update']['region'], 'delete': rec['actions']['delete']['region']}
    boxes = [to_px(e.get('box')) for e in (k1 or {}).get('evidence') or []]
    evidence = {name: round(max([iou(b, region) for b in boxes] or [0.0]), 2) for name, region in targets.items()}
    return {
        'screen': s.get('screen'),
        'k1_extracted': k1 is not None,
        'k1_statement': (k1 or {}).get('statement'),
        'box_states_correct': sum(states.values()), 'box_states_total': len(states),
        'box_states_wrong': [k for k, v in states.items() if not v],
        'control_iou': {k: round(v, 2) for k, v in ious.items()},
        'k1_evidence_iou': evidence,
        'boxes_not_fractions': sum(1 for c in controls if c.get('box') is not None and to_px(c.get('box')) is None),
    }


def cmd_score(label: str) -> None:
    folder = E2 / 'extraction' / label
    samples = sorted(folder.glob('sample-*.json'), key=lambda p: int(p.stem.split('-')[1]))
    results = [score_sample(json.loads(p.read_text())) for p in samples]
    n = len(results)
    lines = [f'# Extraction of K1 from the screenshot: {label}', '',
             f'{n} samples, each in a fresh session that read only the screenshot ({W} x {H} pixels). '
             'Scored against `e1-prototype/evidence/k1_permissions.regions.json`, which the browser recorded.', '',
             '| Sample | K1 extracted | Box states right | K1\'s evidence: overlap with the Recipients row | Recipients\' Create, Update and Delete boxes: overlap | All 8 boxes: mean overlap |',
             '|---|---|---|---|---|---|']
    for i, r in enumerate(results, 1):
        ci = list(r['control_iou'].values())
        ev = r['k1_evidence_iou']
        c = r['control_iou']
        lines.append(f"| {i} | {'yes' if r['k1_extracted'] else 'no'} | {r['box_states_correct']} of {r['box_states_total']}"
                     f"{' (' + ', '.join(r['box_states_wrong']) + ')' if r['box_states_wrong'] else ''} | {ev['row']} | "
                     f"{c['Recipients/create']}, {c['Recipients/update']}, {c['Recipients/delete']} | {sum(ci) / len(ci):.2f} |")
    lines += ['', '**Statements extracted as K1:**', ''] + [f'{i}. {r["k1_statement"]}' for i, r in enumerate(results, 1)]
    lines += ['', 'Overlap is intersection over union, from 0 to 1; 0.5 or more is the usual bar for a match. '
              "Every sample anchored K1 to the whole Recipients row, K1's main region in the graph, and placed each box in its list of controls; "
              'the box overlaps come from that list.']
    (REPO / 'e2-correctness' / 'logs' / f'extraction-{label}.md').write_text('\n'.join(lines) + '\n')
    (folder / 'scores.json').write_text(json.dumps(results, indent=2) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    if sys.argv[1] == 'collect':
        cmd_collect(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        cmd_score(sys.argv[2])
