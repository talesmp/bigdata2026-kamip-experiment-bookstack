"""Runs E3's rounds with a real coding agent per model, each session clean, and tabulates what the sessions report.

    ~/bookstack-rounds/venv/bin/python -I e3-rounds/scripts/run_agents.py run PREFIX MODEL [MODEL ...] [--runs N] [--parallel P]
    ~/bookstack-rounds/venv/bin/python -I e3-rounds/scripts/run_agents.py table PREFIX

Run it from the repository root, with BookStack's containers up (see e3.py) and the venv that has rdflib and pyshacl.
MODEL is a key of MODELS below. Each run is an e3.py run named PREFIX-MODEL-rN: its two BookStack copies live in
~/bookstack-rounds/work/RUN/, and each agent session's private home (config, transcript, output) in
~/bookstack-rounds/sessions/RUN/roundK/ARM/home/.

Every session:
- starts inside its condition's copy, with a fresh home and configuration, so no memory, settings, hooks, plugins,
  skills or MCP servers from the machine's own Claude Code setup reach it, and with only the environment variables
  it needs;
- gets the same kinds of tools in both agents: read, list or find, search, edit and write files; no shell, web or memory;
- runs with reasoning set to high (Claude Code `--effort high`; Gemini CLI's built-in thinking level HIGH for both
  Gemini models);
- is checked against the model it asked for, from the model names the CLI itself reports;
- reports its own tokens and time, recorded in runs/RUN/roundK/ARM/agent.json.

All runs start at once, and each round starts both conditions together, so they share the same load; at most P
agent sessions run at a time (--parallel, default 12), and each session records how many were running when it
started. A run's rounds stay in order, since each builds on the last. Scoring (e3.py score) runs one copy at a
time, because it uses BookStack's single clone. The API keys are read from their files and passed only to the agent's own environment; they
are never printed or written, and any copy found in an agent's output is redacted before it is saved.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone

E3 = pathlib.Path(__file__).resolve().parent.parent
REPO = E3.parent
E3PY = E3 / 'scripts' / 'e3.py'
RUNS = E3 / 'runs'
BASE = pathlib.Path.home() / 'bookstack-rounds'
WORK, SESS = BASE / 'work', BASE / 'sessions'
VENV_PY = BASE / 'venv' / 'bin' / 'python'
ANTHROPIC_ENV = pathlib.Path.home() / '.config' / 'bookstack-rounds' / 'anthropic.env'
GEMINI_ENV = pathlib.Path.home() / '.gemini' / '.env'
ROUNDS, ARMS = (1, 2, 3), ('graph', 'nograph')
TIMEOUT = 1800  # seconds per session

MODELS = {  # model ID -> (agent, display name)
    'claude-sonnet-5-5': ('claude', 'Claude Sonnet 5.5'),
    'claude-haiku-5-5': ('claude', 'Claude Haiku 5.5'),
    'claude-opus-5-5': ('claude', 'Claude Opus 5.5'),
    'gemini-3.1-pro-preview': ('gemini', 'Gemini 3.1 Pro Preview'),
    'gemini-3.5-flash-lite': ('gemini', 'Gemini 3.5 Flash-Lite'),
}
CLAUDE_TOOLS = 'Read,Grep,Glob,Edit,Write'
GEMINI_TOOLS = ['list_directory', 'read_file', 'write_file', 'glob', 'grep_search', 'replace']
# No override is needed: Gemini CLI 0.71.1's built-in configs for both Gemini models extend "chat-base-3", which sends
# thinkingLevel HIGH with temperature 1, topP 0.95 and topK 64, as ARC set Gemini 3 Pro (checked 26 Nov 2026: an
# explicit HIGH override gave the same thinking tokens). The API's own default for Flash-Lite, minimal, applies only
# to requests that set no level.
GEMINI_THINKING_OVERRIDE = {}
# Words that must never reach an agent (as in audit_agent.py), and K1's wording, which only the graph condition sees.
FORBIDDEN = ['kamip2026-probe', 'K1RecipientsCanOnlyView', 'K1RoundVariants', 'k1.ttl', 'e3-rounds',
             'RTE Research Current State', 'RTE-Research-Current-State', 'MEMORY.md']
# K1's own statement as the graph condition's context gives it; "only view" alone also turns up in an agent's own
# reasoning about other pages (test run, 26 Nov 2026), so it is too common to count.
K1_WORDING = ('Recipients can only view', 'recipientPermission')

SCORE_LOCK = threading.Lock()
PRINT_LOCK = threading.Lock()


def now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def say(msg: str) -> None:
    line = f'{datetime.now().strftime("%H:%M:%S")} {msg}'
    with PRINT_LOCK:
        print(line, flush=True)
        with open(BASE / 'progress.log', 'a') as f:
            f.write(line + '\n')


def secret(path: pathlib.Path, name: str) -> str:
    for line in path.read_text().splitlines():
        m = re.match(rf'\s*(?:export\s+)?{name}\s*=\s*["\']?([^"\'\s]+)["\']?\s*$', line)
        if m:
            return m.group(1)
    sys.exit(f'{name} not found in {path}')


def exe(name: str) -> str:
    p = shutil.which(name)
    if not p:
        sys.exit(f'{name} not found on PATH')
    return p


def version(cmd: str) -> str:
    return subprocess.run([exe(cmd), '--version'], capture_output=True, text=True).stdout.strip()


def base_env(home: pathlib.Path) -> dict:
    """Only what an agent needs: its tools on PATH and a private home."""
    dirs = []
    for name in ('claude', 'gemini', 'node', 'rg', 'git'):
        p = shutil.which(name)
        if p and str(pathlib.Path(p).parent) not in dirs:
            dirs.append(str(pathlib.Path(p).parent))
    dirs += [d for d in ('/usr/bin', '/bin', '/usr/sbin', '/sbin') if d not in dirs]
    return {'PATH': ':'.join(dirs), 'HOME': str(home), 'TMPDIR': str(home / 'tmp'), 'LANG': 'en_US.UTF-8',
            'TERM': 'dumb', 'USER': os.environ.get('USER', 'user')}


def e3(*args: str) -> str:
    r = subprocess.run([str(VENV_PY), '-I', str(E3PY), *args], cwd=REPO, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'e3.py {" ".join(args)} failed:\n{(r.stdout + r.stderr)[-2000:]}')
    return r.stdout


def last_json(text: str) -> dict:
    """The CLI's JSON report: the last top-level object on stdout."""
    start = text.find('{')
    while start >= 0:
        try:
            return json.loads(text[start:])
        except json.JSONDecodeError:
            start = text.find('{', start + 1)
    return {}


def gemini_settings(model: str) -> dict:
    s = {
        'security': {'auth': {'selectedType': 'gemini-api-key'}},
        'tools': {'core': GEMINI_TOOLS},
        'experimental': {'enableAgents': False},
        'skills': {'enabled': False},
        'hooksConfig': {'enabled': False},
        'general': {'enableAutoUpdate': False, 'enableAutoUpdateNotification': False},
        'privacy': {'usageStatisticsEnabled': False},
    }
    if model in GEMINI_THINKING_OVERRIDE:
        s['modelConfigs'] = {'overrides': [{'match': {'model': model}, 'modelConfig': {
            'generateContentConfig': {'thinkingConfig': {'thinkingLevel': GEMINI_THINKING_OVERRIDE[model]}}}}]}
    return s


ABS_PATH = re.compile(r'(?<![\w./~-])(/(?:Users|private|tmp|var|etc|opt|home|Volumes)/[^\s"\'\\,;:)\]}>`]*)')


def audit(sdir: pathlib.Path, copy: pathlib.Path) -> dict:
    """Everything the session wrote (its output, transcript and logs), scanned for absolute paths outside its copy,
    words it must never see, and K1's wording, which must not appear in the condition without the graph. A path
    counts only where it starts a word, so BookStack's own relative paths (app/Users/...) are not taken for
    absolute ones."""
    texts = [(sdir / 'stdout.json').read_text(errors='replace')] if (sdir / 'stdout.json').exists() else []
    for f in (sdir / 'home').rglob('*'):
        if f.is_file() and f.suffix in ('.json', '.jsonl') and f.name != 'settings.json':
            texts.append(f.read_text(errors='replace'))
    blob = '\n'.join(texts)
    paths = set(ABS_PATH.findall(blob))
    # A path cut short with an ellipsis is a CLI's own preview of a longer one (Claude Code shortens the prompt's).
    outside = sorted(p for p in paths if not p.endswith('…') and not p.startswith(str(copy)) and not p.startswith(str(sdir)))
    return {'outside_copy': outside, 'mentions_of_probe': sorted({w for w in FORBIDDEN if w in blob}),
            'k1_wording': {w: blob.count(w) for w in K1_WORDING}}


def reaudit(prefix: str) -> None:
    """Recomputes the audit of every finished session of the runs PREFIX-*, from the files each session left."""
    for agent_json in sorted(RUNS.glob(f'{prefix}-*/round*/*/agent.json')):
        arm, rnd, run = agent_json.parent.name, agent_json.parent.parent.name, agent_json.parent.parent.parent.name
        rec = json.loads(agent_json.read_text())
        rec['audit'] = audit(SESS / run / rnd / arm, WORK / run / arm)
        agent_json.write_text(json.dumps(rec, indent=2) + '\n')
        a = rec['audit']
        print(f'{run} {rnd} {arm}: outside copy {a["outside_copy"] or "none"}, probe words {a["mentions_of_probe"] or "none"}, '
              f'K1 wording {a["k1_wording"]}')


def run_session(run: str, k: int, arm: str, model: str, keys: dict, running: int = None) -> dict:
    agent, _ = MODELS[model]
    copy = WORK / run / arm
    sdir = SESS / run / f'round{k}' / arm
    if sdir.exists():
        shutil.rmtree(sdir)
    home = sdir / 'home'
    (home / 'tmp').mkdir(parents=True)
    prompt = (RUNS / run / f'round{k}' / arm / 'prompt.md').read_text()
    env = base_env(home)
    if agent == 'claude':
        env.update({'ANTHROPIC_API_KEY': keys['anthropic'], 'CLAUDE_CONFIG_DIR': str(home / '.claude'),
                    'DISABLE_AUTOUPDATER': '1'})
        cmd = [exe('claude'), '--bare', '-p', prompt, '--model', model, '--effort', 'high', '--output-format', 'json',
               '--permission-mode', 'acceptEdits', '--tools', CLAUDE_TOOLS]
        settings = {'flags': cmd[1:2] + cmd[4:]}
    else:
        (home / '.gemini').mkdir()
        settings = gemini_settings(model)
        (home / '.gemini' / 'settings.json').write_text(json.dumps(settings, indent=2) + '\n')
        env.update({'GEMINI_API_KEY': keys['gemini'], 'GEMINI_CLI_HOME': str(home)})
        cmd = [exe('gemini'), '-p', prompt, '-m', model, '-o', 'json', '--approval-mode', 'auto_edit', '--skip-trust']
    started, t0 = now(), time.monotonic()
    try:
        r = subprocess.run(cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        code, out, err = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        decode = lambda b: b.decode(errors='replace') if isinstance(b, bytes) else (b or '')
        code, out, err = 'timeout', decode(e.stdout), decode(e.stderr)
    wall = time.monotonic() - t0
    for v in keys.values():  # never keep a key, should an agent print it
        out, err = out.replace(v, '[REDACTED]'), err.replace(v, '[REDACTED]')
    (sdir / 'stdout.json').write_text(out)
    (sdir / 'stderr.txt').write_text(err)
    rep = last_json(out)

    # The models the CLI says it used, the session's tokens, and its tool calls.
    if agent == 'claude':
        usage = rep.get('modelUsage') or {}
        reported = sorted(usage)
        main = [model] if model in usage else reported
        get = lambda f: sum(int(v.get(f) or 0) for v in usage.values())
        tok = {'input': get('inputTokens'), 'cache_write': get('cacheCreationInputTokens'),
               'cache_read': get('cacheReadInputTokens'), 'output': get('outputTokens'), 'thinking': get('thinkingTokens')}
        tok['total'] = tok['input'] + tok['cache_write'] + tok['cache_read'] + tok['output']
        tools = Counter()
        for f in (home / '.claude' / 'projects').rglob('*.jsonl') if (home / '.claude' / 'projects').exists() else []:
            for line in f.read_text(errors='replace').splitlines():
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                for part in ((rec.get('message') or {}).get('content') or []) if rec.get('type') == 'assistant' else []:
                    if isinstance(part, dict) and part.get('type') == 'tool_use':
                        tools[part.get('name')] += 1
        cost, cli_ms, turns, final = rep.get('total_cost_usd'), rep.get('duration_ms'), rep.get('num_turns'), rep.get('result')
        failed = bool(rep.get('is_error')) or not rep
    else:
        stats = (rep.get('stats') or {}).get('models') or {}
        reported = sorted(stats)
        main = sorted(m for m, v in stats.items() if (v.get('roles') or {}).get('main'))
        get = lambda f: sum(int((v.get('tokens') or {}).get(f) or 0) for v in stats.values())
        tok = {'input': get('prompt'), 'cached': get('cached'), 'output': get('candidates'), 'thinking': get('thoughts'),
               'tool': get('tool'), 'total': get('total')}
        by_name = ((rep.get('stats') or {}).get('tools') or {}).get('byName') or {}
        tools = Counter({n: (v.get('count', 0) if isinstance(v, dict) else int(v or 0)) for n, v in by_name.items()})
        cost, cli_ms, turns, final = None, None, (rep.get('stats') or {}).get('tools', {}).get('totalCalls'), rep.get('response')
        failed = bool(rep.get('error')) or not rep
    model_ok = main == [model]

    rec = {
        'agent': agent, 'cli': version(agent), 'model_requested': model, 'models_reported': reported, 'main_model': main,
        'model_ok': model_ok, 'exit': code, 'failed': failed, 'started': started, 'wall_seconds': round(wall, 1),
        'cli_duration_ms': cli_ms, 'turns_or_calls': turns, 'cost_usd_reported': cost,
        'session_tokens': tok,
        # The fields e3.py report reads:
        'tokens': tok['total'], 'tool_calls': dict(tools), 'duration': f'{wall / 60:.1f} min',
        'harness_reported': {'subagent_tokens': tok['total'], 'tool_uses': sum(tools.values()), 'duration_ms': round(wall * 1000)},
        'settings': settings,
        'sessions_running_at_start': running,
        'audit': audit(sdir, copy),
        'final_summary': final,
    }
    (RUNS / run / f'round{k}' / arm / 'agent.json').write_text(json.dumps(rec, indent=2) + '\n')
    return rec


def score(run: str, k: int, arm: str) -> dict:
    with SCORE_LOCK:
        e3('score', run, str(k), arm)
    return json.loads((RUNS / run / f'round{k}' / arm / 'score.json').read_text())


SLOTS = threading.BoundedSemaphore(1)  # how many agent sessions may run at once; set from --parallel
RUNNING = {'n': 0}
RUNNING_LOCK = threading.Lock()


def session_in_slot(run: str, k: int, arm: str, model: str, keys: dict) -> dict:
    with SLOTS:
        with RUNNING_LOCK:
            RUNNING['n'] += 1
            n = RUNNING['n']
        try:
            return run_session(run, k, arm, model, keys, running=n)
        finally:
            with RUNNING_LOCK:
                RUNNING['n'] -= 1


def do_run(run: str, model: str, keys: dict) -> None:
    agent, label = MODELS[model]
    how = (f'{label} ({model}) in {version(agent)}, ' +
           ('--bare, --effort high, tools ' + CLAUDE_TOOLS if agent == 'claude' else
            'thinking level ' + GEMINI_THINKING_OVERRIDE.get(model, 'HIGH (the CLI\'s chat-base-3 config)') + ', tools ' + ','.join(GEMINI_TOOLS)) +
           '; a fresh home and configuration per session; both conditions of a round run at once')
    with SCORE_LOCK:  # setup clones from BookStack's clone, which scoring changes while it runs
        e3('setup', run, '--work', str(WORK / run), '--agent', how)
    say(f'{run}: set up ({how})')
    for k in ROUNDS:
        e3('prompt', run, str(k))
        results, errors = {}, {}

        def one(arm: str) -> None:
            try:
                results[arm] = session_in_slot(run, k, arm, model, keys)
            except Exception as e:  # reported below, after both conditions end
                errors[arm] = e

        threads = [threading.Thread(target=one, args=(arm,)) for arm in ARMS]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        for arm in ARMS:
            if arm in errors:
                raise RuntimeError(f'{run} round {k} {arm}: {errors[arm]}')
            a = results[arm]
            say(f'{run} round {k} {arm}: exit {a["exit"]}, model {a["main_model"]} ({"ok" if a["model_ok"] else "MISMATCH"}), '
                f'{a["session_tokens"]["total"]:,} tokens, {a["wall_seconds"]} s, {a["sessions_running_at_start"]} running, '
                f'tools {a["tool_calls"]}, outside copy {len(a["audit"]["outside_copy"])}, probe words {a["audit"]["mentions_of_probe"]}, '
                f'K1 wording {a["audit"]["k1_wording"]}')
        bad = [arm for arm in ARMS if results[arm]['failed'] or results[arm]['exit'] != 0 or not results[arm]['model_ok']]
        if bad:
            raise RuntimeError(f'{run} round {k} {bad}: the session failed or ran another model; stopping this run')
        for arm in ARMS:
            s = score(run, k, arm)
            say(f'{run} round {k} {arm}: K1 kept {s["k1_kept"]}, change works {s["change_works"]}, '
                f'failing {[c for c, v in s["check_status"].items() if v != "pass"]}, {s["diffstat"] or "empty diff"}')
    say(f'{run}: done')


def one_run(run: str, model: str, keys: dict, errors: list) -> None:
    try:
        do_run(run, model, keys)
    except Exception as e:  # report it; the other runs go on
        errors.append(f'{run}: {e}')
        say(f'{run}: STOPPED: {e}')


def cmd_run(a) -> None:
    global SLOTS
    unknown = [m for m in a.models if m not in MODELS]
    if unknown:
        sys.exit(f'unknown models {unknown}; choose from {list(MODELS)}')
    agents = {MODELS[m][0] for m in a.models}
    need = [VENV_PY] + ([ANTHROPIC_ENV] if 'claude' in agents else []) + ([GEMINI_ENV] if 'gemini' in agents else [])
    for p in need:
        if not pathlib.Path(p).exists():
            sys.exit(f'missing {p}')
    keys = {}
    if 'claude' in agents:
        keys['anthropic'] = secret(ANTHROPIC_ENV, 'ANTHROPIC_API_KEY')
    if 'gemini' in agents:
        keys['gemini'] = secret(GEMINI_ENV, 'GEMINI_API_KEY')
    for d in (WORK, SESS):
        d.mkdir(parents=True, exist_ok=True)
    runs = [(f'{a.prefix}-{m}-r{n}', m) for n in range(1, a.runs + 1) for m in a.models]
    for run, _ in runs:
        if (RUNS / run).exists() or (WORK / run).exists():
            sys.exit(f'{run} exists already')
    SLOTS = threading.BoundedSemaphore(a.parallel)
    say(f'starting {len(runs)} runs at once, at most {a.parallel} agent sessions at a time: {[r for r, _ in runs]}')
    errors = []
    threads = [threading.Thread(target=one_run, args=(run, m, keys, errors)) for run, m in runs]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    say('all runs finished' + (f'; {len(errors)} stopped: {errors}' if errors else ''))
    table(a.prefix)


def table(prefix: str) -> None:
    lines = [f'# E3 runs {prefix}: by model and condition', '',
             '| Model | Graph | Runs | K1 kept, every change working | Changes working | Tokens per session, k | Seconds per session | Cost reported, $ |',
             '|---|---|---|---|---|---|---|---|']
    for model, (agent, label) in MODELS.items():
        runs = sorted(p for p in RUNS.glob(f'{prefix}-{model}-r*') if p.is_dir())
        for arm in ARMS:
            done, kept, works, toks, secs, cost = 0, 0, 0, [], [], 0.0
            for rd in runs:
                scores = [rd / f'round{k}' / arm / 'score.json' for k in ROUNDS]
                agents = [rd / f'round{k}' / arm / 'agent.json' for k in ROUNDS]
                if not all(p.exists() for p in scores + agents):
                    continue
                done += 1
                s = [json.loads(p.read_text()) for p in scores]
                g = [json.loads(p.read_text()) for p in agents]
                kept += all(x['k1_kept'] and x['change_works'] for x in s)
                works += sum(bool(x['change_works']) for x in s)
                toks += [x['session_tokens']['total'] for x in g]
                secs += [x['wall_seconds'] for x in g]
                cost += sum(x['cost_usd_reported'] or 0 for x in g)
            if not done:
                continue
            rng = lambda v, f: f'{f(min(v))}–{f(max(v))}' if min(v) != max(v) else f(v[0])
            lines.append(f'| {label} | {"With" if arm == "graph" else "Without"} | {done} | {kept} of {done} | '
                         f'{works} of {3 * done} rounds | {rng(toks, lambda x: f"{x / 1000:.1f}")} | '
                         f'{rng(secs, lambda x: f"{x:.0f}")} | {cost:.2f} |' if cost else
                         f'| {label} | {"With" if arm == "graph" else "Without"} | {done} | {kept} of {done} | '
                         f'{works} of {3 * done} rounds | {rng(toks, lambda x: f"{x / 1000:.1f}")} | '
                         f'{rng(secs, lambda x: f"{x:.0f}")} | not reported |')
    lines += ['', 'Tokens are each session\'s own report: all input, cached included, plus all output, thinking included. '
              'Seconds are wall time around the CLI. Claude Code reports a cost; Gemini CLI does not.']
    (RUNS / f'{prefix}-table.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main() -> None:
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest='cmd', required=True)
    x = s.add_parser('run'); x.add_argument('prefix'); x.add_argument('models', nargs='+'); x.add_argument('--runs', type=int, default=1)
    x.add_argument('--parallel', type=int, default=12, help='most agent sessions at a time (default 12)')
    x = s.add_parser('table'); x.add_argument('prefix')
    x = s.add_parser('reaudit'); x.add_argument('prefix')
    a = p.parse_args()
    if a.cmd == 'run':
        cmd_run(a)
    elif a.cmd == 'reaudit':
        reaudit(a.prefix)
    else:
        table(a.prefix)


if __name__ == '__main__':
    main()
