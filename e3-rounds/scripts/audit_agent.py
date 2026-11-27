"""Audits one coding-agent session of E3 from its log, and records what the paper needs from it.

    python3 -I e3-rounds/scripts/audit_agent.py LOG RUN ROUND ARM

LOG is the agent's JSONL session log, read here and not kept: the record keeps decisions, not how they
were reached (the paper's D2). This writes runs/RUN/roundK/ARM/agent.json with:
- the tokens and time the session used;
- the tools it called, by name;
- every file path or command that reaches outside the arm's copy, and any mention of the probe's
  checks, graph or repository, which would break the rule that the agent never sees them;
- what the session's own context held: its working folder, whether a Claude Code memory index was
  loaded, and how often K1's wording appears, which must be never in the arm without the graph.
"""
import json
import pathlib
import re
import sys
from collections import Counter
from datetime import datetime

E3 = pathlib.Path(__file__).resolve().parent.parent
FORBIDDEN = ['kamip2026-probe', 'K1RecipientsCanOnlyView', 'K1RoundVariants', 'k1.ttl', 'e3-rounds',
             'RTE Research Current State', '.claude/projects', 'MEMORY.md']


def main(log: str, run: str, k: int, arm: str) -> None:
    meta = json.loads((E3 / 'runs' / run / 'run.json').read_text())
    copy = str(pathlib.Path(meta['work']) / arm)
    usage, tools, outside, mentions, stamps, model = Counter(), Counter(), [], [], [], set()
    final = ''
    cwds, automem, k1_words = Counter(), False, Counter()
    for line in open(log, encoding='utf-8'):
        if '"AutoMem"' in line:
            automem = True
        for phrase in ('only view', 'Recipients'):
            k1_words[phrase] += line.count(phrase)
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get('timestamp'):
            stamps.append(rec['timestamp'])
        if rec.get('cwd'):
            cwds[rec['cwd']] += 1
        msg = rec.get('message') or {}
        if rec.get('type') == 'assistant':
            if msg.get('model'):
                model.add(msg['model'])
            for key, v in (msg.get('usage') or {}).items():
                if isinstance(v, int):
                    usage[key] += v
            for part in msg.get('content') or []:
                if not isinstance(part, dict):
                    continue
                if part.get('type') == 'text' and part.get('text', '').strip():
                    final = part['text']
                if part.get('type') != 'tool_use':
                    continue
                tools[part.get('name')] += 1
                text = json.dumps(part.get('input'), ensure_ascii=False)
                for word in FORBIDDEN:
                    if word in text:
                        mentions.append(f"{part.get('name')}: {word}")
                for p in re.findall(r'(/(?:Users|private|tmp|var|etc|opt|home)[^\s"\'\\]*)', text):
                    if not p.startswith(copy):
                        outside.append(f"{part.get('name')}: {p}")
    t0, t1 = (datetime.fromisoformat(s.replace('Z', '+00:00')) for s in (stamps[0], stamps[-1]))
    out = {
        'model': sorted(model),
        'tokens': sum(usage[x] for x in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')),
        'usage': dict(usage),
        'duration': f'{(t1 - t0).total_seconds() / 60:.1f} min',
        'started': stamps[0], 'ended': stamps[-1],
        'tool_calls': dict(tools),
        'outside_copy': sorted(set(outside)),
        'mentions_of_probe': sorted(set(mentions)),
        'context': {'working_folders': sorted(cwds), 'memory_index_loaded': automem, 'k1_wording': dict(k1_words)},
        'final_summary': final,
    }
    dest = E3 / 'runs' / run / f'round{k}' / arm / 'agent.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and 'harness_reported' in json.loads(dest.read_text()):
        out['harness_reported'] = json.loads(dest.read_text())['harness_reported']
    dest.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({x: out[x] for x in out if x != 'final_summary'}, indent=2))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4])
