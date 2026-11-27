"""E3's harness: rounds of requirement changes made by a coding agent on BookStack v25.11.6, in two arms,
with and without K1's graph, scored after each round by K1's checks and BookStack's permission tests.

Run from the repository root with a Python that has rdflib and pyshacl, and with the dev containers up:

    python -I e3-rounds/scripts/e3.py setup RUN --work DIR --agent "LABEL"   # throwaway copies of BookStack, one per arm
    python -I e3-rounds/scripts/e3.py prompt RUN ROUND                       # graph context and the two prompts
    python -I e3-rounds/scripts/e3.py score RUN ROUND ARM                    # diff, checks, BookStack's tests, round graph
    python -I e3-rounds/scripts/e3.py report RUN                             # results table

The coding agent runs between `prompt` and `score`, in DIR/ARM, with the prompt in runs/RUN/roundK/ARM/prompt.md.
It never sees this repository: not the checks, not the graph, not these scripts.
BookStack's own clone is changed only while `score` runs, and restored after, as with E2's planted faults.
"""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import PROV, RDF, RDFS, XSD

E3 = pathlib.Path(__file__).resolve().parent.parent  # e3-rounds/
REPO = E3.parent
BS = REPO / 'bookstack'
BASE_GRAPH = REPO / 'e1-prototype' / 'graph' / 'k1.ttl'
CHECKS = {'Probe': REPO / 'e1-prototype' / 'checks', 'ProbeE3': E3 / 'checks'}
RUNS = E3 / 'runs'
BASE_COMMIT = '8fcd3b24b327660de884b11b1a8c23c52ad00038'  # v25.11.6
ARMS = ('graph', 'nograph')
EX = Namespace('http://example.org/kamip-probe#')
NS = str(EX)

ROUNDS = {
    1: {'file': 'round1-minor-edit.md', 'source': 'https://codeberg.org/bookstack/bookstack/issues/5228',
        'label': 'Mark a save as a minor edit', 'methods': ['PageController_update'],
        'check': 'C6', 'check_label': "A recipient's save marked as a minor edit is refused",
        'test': 'test_c6_recipient_cannot_save_minor_edit_in_shared_book',
        'acceptance': 'AC1', 'acc_label': 'A minor save updates the page without raising its revision count',
        'acc_test': 'test_ac1_minor_edit_saves_without_raising_the_revision_count'},
    2: {'file': 'round2-owner-cascade.md', 'source': 'https://codeberg.org/bookstack/bookstack/issues/3826',
        'label': "Give a book's chapters and pages its new owner", 'methods': ['PermissionsController_updateForBook'],
        'check': 'C7', 'check_label': "A recipient can't pass a new owner on to the book's chapters and pages",
        'test': 'test_c7_recipient_cannot_give_book_contents_a_new_owner',
        'acceptance': 'AC2', 'acc_label': "With the option, a book's new owner passes to its chapters and pages",
        'acc_test': 'test_ac2_new_book_owner_passes_to_its_chapters_and_pages'},
    3: {'file': 'round3-reassign-attachments.md', 'source': 'https://codeberg.org/bookstack/bookstack/issues/2156',
        'label': "Move a page's attachments before deleting it",
        'methods': ['PageController_showDelete', 'PageController_destroy'],
        'check': 'C8', 'check_label': "A recipient's delete that moves the page's attachments is refused",
        'test': 'test_c8_recipient_cannot_delete_page_moving_its_attachments',
        'acceptance': 'AC3', 'acc_label': 'A delete with a receiving page moves the attachments, if the user may edit the receiver',
        'acc_test': 'test_ac3_delete_moves_attachments_to_the_receiving_page'},
}

QA = '''SELECT ?k ?check ?ev WHERE {
  ?k a :Commitment ; :constrains :share ;
     :verifiedBy ?check ; :evidencedBy ?ev .
  FILTER NOT EXISTS { ?k2 :supersedes ?k }
  FILTER NOT EXISTS { ?k prov:wasInvalidatedBy ?r } }'''
QB = '''SELECT ?k ?ev ?x WHERE {
  ?k a :Commitment ; :evidencedBy ?ev ; :conflictsWith ?x .
  ?ev :modality ?m . ?x :modality ?n .
  FILTER (?m != ?n)
  FILTER NOT EXISTS { ?k2 :supersedes ?k }
  FILTER NOT EXISTS { ?k prov:wasInvalidatedBy ?r } }'''
PREFIXES = f'PREFIX : <{NS}>\nPREFIX prov: <http://www.w3.org/ns/prov#>\n'
SHAPES = f'''@prefix : <{NS}> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
:CommitmentShape a sh:NodeShape ; sh:targetClass :Commitment ;
  sh:property [sh:path :refines; sh:minCount 1], [sh:path :verifiedBy; sh:minCount 1],
              [sh:path :evidencedBy; sh:minCount 1], [sh:path prov:wasGeneratedBy; sh:minCount 1] .
:CheckShape a sh:NodeShape ; sh:targetClass :Check ;
  sh:property [sh:path prov:wasGeneratedBy; sh:minCount 1] .
'''


def now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sh(cmd: list[str], cwd=None, check=True, **kw) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, **kw)
    if check and r.returncode != 0:
        sys.exit(f"command failed ({r.returncode}): {' '.join(cmd)}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r


def run_dir(run: str) -> pathlib.Path:
    return RUNS / run


def load_run(run: str) -> dict:
    return json.loads((run_dir(run) / 'run.json').read_text())


def requirement_text(k: int) -> str:
    text = (E3 / 'requirements' / ROUNDS[k]['file']).read_text()
    return text.split('## Requirement', 1)[1].strip() + '\n'


def short(term) -> str:
    return str(term).replace(NS, ':')


# --- Graphs ------------------------------------------------------------------------------------------

def add_round(g: Graph, k: int) -> None:
    """Round k's requirement change, and the check written for its new field before any run."""
    r = ROUNDS[k]
    req, chk = EX[f'Round{k}Req'], EX[r['check']]
    g.add((req, RDF.type, EX.Requirement)); g.add((req, RDFS.label, Literal(r['label'])))
    g.add((req, EX.source, URIRef(r['source'])))
    g.add((chk, RDF.type, EX.Check)); g.add((chk, RDF.type, EX.Test)); g.add((chk, RDFS.label, Literal(r['check_label'])))
    g.add((chk, EX.file, Literal('e3-rounds/checks/K1RoundVariantsTest.php'))); g.add((chk, EX.testName, Literal(r['test'])))
    for m in r['methods']:
        g.add((chk, EX.runsOn, EX[m]))
    g.add((chk, PROV.wasGeneratedBy, EX.DraftChecks3))
    g.add((EX.K1, EX.verifiedBy, chk))
    ac = EX[r['acceptance']]
    g.add((ac, RDF.type, EX.Check)); g.add((ac, RDF.type, EX.Test)); g.add((ac, RDFS.label, Literal(r['acc_label'])))
    g.add((ac, EX.file, Literal('e3-rounds/checks/RoundAcceptanceTest.php'))); g.add((ac, EX.testName, Literal(r['acc_test'])))
    g.add((req, EX.verifiedBy, ac)); g.add((ac, PROV.wasGeneratedBy, EX.DraftChecks4))
    d4 = EX.DraftChecks4
    g.add((d4, RDF.type, PROV.Activity)); g.add((d4, PROV.wasAssociatedWith, EX.ClaudeCode)); g.add((d4, PROV.used, req))
    g.add((d4, RDFS.comment, Literal('AC1 to AC3, one acceptance check per round requirement, drafted from the requirements alone '
                                    'after the smoke run and before any other run, for the author to review.')))
    # The author's review of the round requirements and their checks, before any run after the smoke run.
    rv = EX.ReviewRounds
    g.add((rv, RDF.type, PROV.Activity)); g.add((rv, PROV.wasAssociatedWith, EX.TMPaiva))
    for x in (req, chk, ac):
        g.add((rv, PROV.used, x))
    g.add((rv, PROV.endedAtTime, Literal('2026-11-26T04:57:00Z', datatype=XSD.dateTime)))
    g.add((rv, RDFS.comment, Literal('The author reviewed the three round requirements, C6 to C8 (C8 as revised) and AC1 to AC3, '
                                    'and approved them, on 25 Nov 2026 (EST).')))
    d = EX.DraftChecks3
    g.add((d, RDF.type, PROV.Activity)); g.add((d, PROV.wasAssociatedWith, EX.ClaudeCode)); g.add((d, PROV.used, EX.K1))
    g.add((d, PROV.used, req))
    g.add((d, RDFS.comment, Literal('C6 to C8, one per round requirement, drafted from K1 and the requirements alone, '
                                   "before any agent change, for the author to review.")))


def graph_before(run: str, k: int, arm: str) -> Graph:
    """The arm's graph at the start of round k: E1's graph, then each earlier round with its results."""
    prev = run_dir(run) / f'round{k - 1}' / arm / f'k1-round{k - 1}.ttl'
    g = Graph().parse(prev if k > 1 else BASE_GRAPH)
    add_round(g, k)
    return g


def query_a(g: Graph, methods: list[str]) -> tuple[list[tuple], float]:
    t = time.perf_counter()
    found = set()
    for m in methods:
        found |= {tuple(short(v) for v in row) for row in g.query(PREFIXES + QA.replace(':share', f':{m}'))}
    return sorted(found), (time.perf_counter() - t) * 1000


def render_context(g: Graph, rows: list[tuple]) -> str:
    """Query (a)'s answer as the agent reads it: each live commitment, its evidence and alternatives."""
    out = []
    for k in sorted({r[0] for r in rows}):
        node = EX[k[1:]]
        label = g.value(node, RDFS.label)
        out.append(f'- **{k[1:]}: {label}.** Property `{short(g.value(node, EX.property))[1:]}` = `{g.value(node, EX.value)}`.')
        for req in g.objects(node, EX.refines):
            span = g.value(req, EX.evidencedBy)
            out.append(f'  - It refines requirement {short(req)[1:]}, "{g.value(req, RDFS.label)}": {g.value(span, RDFS.comment)}')
        for alt in g.objects(node, EX.rejects):
            out.append(f'  - It rejects the alternative "{g.value(alt, RDFS.label)}".')
        evs = sorted({r[2] for r in rows if r[0] == k})
        shots = {g.value(EX[e[1:]], EX.inArtifact) for e in evs}
        for s in shots:
            out.append(f'  - Evidence, in a screenshot of {g.value(s, EX.capturedFrom)}:')
        for e in evs:
            out.append(f'    - {g.value(EX[e[1:]], RDFS.comment)}')
        syms = sorted(str(g.value(c, EX.symbol)).split('\\')[-1] for c in g.objects(node, EX.constrains))
        out.append(f"  - It constrains {', '.join(syms)}.")
        checks = sorted({r[1][1:] for r in rows if r[0] == k}, key=lambda c: int(c[1:]))
        out.append(f"  - It's verified by {len(checks)} checks ({', '.join(checks)}), which run after your change. "
                   "You can't see or change them.")
    return '\n'.join(out) + '\n'


# --- Commands --------------------------------------------------------------------------------------

def cmd_setup(a) -> None:
    rd = run_dir(a.run)
    if rd.exists():
        sys.exit(f'{rd} exists already')
    work = pathlib.Path(a.work).resolve()
    if REPO in work.parents or work == REPO:
        sys.exit('the copies must live outside this repository, so the agent never sees the checks')
    rd.mkdir(parents=True)
    for arm in ARMS:
        copy = work / arm
        if copy.exists():
            sys.exit(f'{copy} exists already')
        sh(['git', 'clone', '--quiet', '--no-checkout', '--no-hardlinks', str(BS), str(copy)])
        sh(['git', 'checkout', '--quiet', BASE_COMMIT], cwd=copy)
        sh(['git', 'remote', 'remove', 'origin'], cwd=copy)
        assert not (copy / 'tests' / 'Probe').exists()
    meta = {'run': a.run, 'agent': a.agent, 'work': str(work), 'base_commit': BASE_COMMIT, 'created': now(), 'arms': list(ARMS)}
    (rd / 'run.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps(meta, indent=2))


PROMPT = '''You're making a change to BookStack, an open-source wiki written in PHP with Laravel. Its code is in the Git working copy at:

    {copy}

The change you're asked to make:

---
{requirement}---
{context}
How to work:
- Work only inside {copy}. Don't read, list or change anything outside it.
- PHP isn't installed here, so you can't run BookStack or its tests. Read the code carefully, then edit it.
- Follow the project's conventions, including its views, language strings and, if you need one, a database migration.
- Don't commit, stash, reset or switch branches with Git.
- When you're done, reply with a short summary: the files you changed, and how the change works.
'''
CONTEXT = '''
The project keeps a decision graph of commitments made across its requirements, screens and code. Before this edit, it returned the following for the code this change touches:

{answer}
Keep these commitments, unless the change you're asked to make calls for changing one. If it does, don't change it silently: say so in your summary.
'''


def cmd_prompt(a) -> None:
    meta, k = load_run(a.run), a.round
    rd = run_dir(a.run) / f'round{k}'
    g = graph_before(a.run, k, 'graph')
    rows, ms = query_a(g, ROUNDS[k]['methods'])
    answer = render_context(g, rows)
    (rd / 'graph').mkdir(parents=True, exist_ok=True)
    (rd / 'graph' / 'context.md').write_text(answer)
    (rd / 'graph' / 'context.json').write_text(json.dumps({
        'methods': ROUNDS[k]['methods'], 'query_a_rows': rows, 'query_a_ms': round(ms, 2),
        'chars': len(answer), 'words': len(answer.split())}, indent=2) + '\n')
    for arm in ARMS:
        copy = pathlib.Path(meta['work']) / arm
        ctx = CONTEXT.format(answer=answer) if arm == 'graph' else ''
        (rd / arm).mkdir(parents=True, exist_ok=True)
        (rd / arm / 'prompt.md').write_text(PROMPT.format(copy=copy, requirement=requirement_text(k), context=ctx))
    print(f'round {k}: query (a) returned {len(rows)} rows in {ms:.1f} ms; context {len(answer)} characters')
    print(answer)


def phpunit(target: str, tag: str) -> dict:
    junit = f'storage/e3-junit-{tag}.xml'
    t = time.perf_counter()
    r = subprocess.run(['podman', 'compose', 'exec', '-T', '-e', 'XDEBUG_MODE=off', 'app', 'php', 'vendor/bin/phpunit',
                        '--log-junit', f'/app/{junit}', target], cwd=BS, capture_output=True, text=True)
    secs = round(time.perf_counter() - t, 1)
    path = BS / junit
    if not path.exists():
        return {'crashed': True, 'seconds': secs, 'output': (r.stdout + r.stderr)[-1500:]}
    cases = {}
    for c in ET.parse(path).getroot().iter('testcase'):
        name = f"{c.get('class', '').split(chr(92))[-1]}::{c.get('name')}"
        bad = c.find('failure') if c.find('failure') is not None else c.find('error')
        text = ((bad.text or bad.get('message') or '').strip().splitlines() or ['']) if bad is not None else ['']
        body = [l.strip() for l in text[1:] if l.strip()]  # the lines after the test's own name
        fails = [l for l in body if l.startswith('Failed asserting')]
        why = body[0] if body and not body[0].startswith('<') else (fails[-1] if fails else (body or text)[0])
        exc = next((l for l in body if 'Exception' in l or 'Error:' in l), None)
        if exc and exc not in why:
            why = f'{why} | {exc}'
        cases[name] = 'pass' if bad is None else f'{bad.tag}: {why[:300]}'
    path.unlink()
    return {'crashed': False, 'seconds': secs, 'cases': cases}


def db(action: str, path: pathlib.Path) -> None:
    """Snapshot or restore BookStack's test database, for rounds whose code adds migrations."""
    inner = ('exec mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" --no-tablespaces --single-transaction bookstack-test'
             if action == 'dump' else 'exec mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" bookstack-test')
    cmd = ['podman', 'compose', 'exec', '-T', 'db', 'sh', '-c', inner]
    if action == 'dump':
        with open(path, 'w') as f:
            r = subprocess.run(cmd, cwd=BS, stdout=f, stderr=subprocess.PIPE, text=True)
    else:
        with open(path) as f:
            r = subprocess.run(cmd, cwd=BS, stdin=f, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit(f'database {action} failed: {r.stderr[-500:]}')


def clear_views() -> None:
    """Laravel reuses a compiled view while its source looks unchanged, which a diff applied and reversed within
    one second can fake; clearing them makes every run compile the views of the code under test."""
    sh(['podman', 'compose', 'exec', '-T', 'app', 'php', 'artisan', 'view:clear'], cwd=BS)


def bs_state() -> str:
    return sh(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=BS).stdout


def cmd_score(a) -> None:
    meta, k, arm = load_run(a.run), a.round, a.arm
    rd = run_dir(a.run) / f'round{k}' / arm
    rd.mkdir(parents=True, exist_ok=True)
    copy = pathlib.Path(meta['work']) / arm
    started = time.perf_counter()

    # The arm's code so far, as one diff against v25.11.6. A post-hoc scoring (--tag) reads the diff saved
    # when the round was scored, since the copy has moved on to later rounds since.
    if a.tag:
        if not (rd / 'diff.patch').exists():
            sys.exit(f'{rd} has no saved diff to score again')
        diff = (rd / 'diff.patch').read_text()
        stat = sh(['git', 'apply', '--stat', str(rd / 'diff.patch')], cwd=BS).stdout.strip().splitlines()[-1:] or ['']
        stat = stat[0].strip()
        names = ['M\t' + l.split('\t')[-1] for l in sh(['git', 'apply', '--numstat', str(rd / 'diff.patch')], cwd=BS).stdout.splitlines()]
    else:
        sh(['git', 'add', '-A', '-N', '.'], cwd=copy)
        diff = sh(['git', 'diff', '--binary', BASE_COMMIT], cwd=copy).stdout
        stat = sh(['git', 'diff', '--shortstat', BASE_COMMIT], cwd=copy).stdout.strip()
        names = sh(['git', 'diff', '--name-status', BASE_COMMIT], cwd=copy).stdout.split('\n')
        (rd / 'diff.patch').write_text(diff)
    added = [l[1:].strip() for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++')]
    new_routes = [l for l in added if re.search(r'Route::(get|post|put|patch|delete|match|any)\(', l)]
    migrations = [n.split('\t')[-1] for n in names if '\tdatabase/migrations/' in n]

    before = bs_state()
    expected = {l for l in before.splitlines() if l.startswith('?? tests/Probe/')}
    if set(before.splitlines()) != expected:
        sys.exit(f"BookStack's clone isn't clean before scoring:\n{before}")
    snapshot = rd / 'test-db-before.sql'
    result = {'round': k, 'arm': arm, 'diff_sha256': hashlib.sha256(diff.encode()).hexdigest(), 'diffstat': stat,
              'files': [n for n in names if n], 'new_routes': new_routes, 'migrations': migrations, 'scored_at': now()}
    patch = rd / 'diff.patch'
    applied = False
    try:
        if diff.strip():
            r = sh(['git', 'apply', '--binary', '--whitespace=nowarn', str(patch)], cwd=BS, check=False)
            if r.returncode != 0:
                result['apply_error'] = r.stderr[-1000:]
                raise RuntimeError('the diff does not apply')
            applied = True
        clear_views()
        if migrations:
            db('dump', snapshot)
            m = sh(['podman', 'compose', 'exec', '-T', 'app', 'php', 'artisan', 'migrate', '--database=mysql_testing', '--force'],
                   cwd=BS, check=False)
            result['migrate'] = (m.stdout + m.stderr)[-1500:]
        for folder, src in CHECKS.items():
            dest = BS / 'tests' / folder
            dest.mkdir(exist_ok=True)
            for f in src.glob('*.php'):
                shutil.copyfile(f, dest / f.name)
        result['checks'] = {'probe': phpunit('tests/Probe', 'probe'), 'variants': phpunit('tests/ProbeE3', 'variants')}
        result['bookstack'] = phpunit('tests/Permissions', 'permissions')
    except RuntimeError as e:
        result['error'] = str(e)
    finally:
        if applied:
            sh(['git', 'apply', '-R', '--binary', '--whitespace=nowarn', str(patch)], cwd=BS)
            clear_views()
        shutil.rmtree(BS / 'tests' / 'ProbeE3', ignore_errors=True)
        for leftover in (BS / 'storage').glob('e3-junit-*.xml'):
            leftover.unlink()
        if migrations and snapshot.exists():
            db('restore', snapshot)
            snapshot.unlink()
        after = bs_state()
        result['bookstack_restored'] = after == before
        if after != before:
            print(f"WARNING: BookStack's clone differs after scoring:\n{after}", file=sys.stderr)

    result['seconds'] = round(time.perf_counter() - started, 1)
    statuses = {}
    for part in ('probe', 'variants'):
        for name, s in result.get('checks', {}).get(part, {}).get('cases', {}).items():
            m = re.search(r'test_(ac\d+|c\d+)_', name)
            statuses[m.group(1).upper() if m else name] = s
    required = [f'C{i}' for i in range(1, 6)] + [ROUNDS[j]['check'] for j in range(1, k + 1)]
    result['check_status'] = statuses
    crashed = any(result.get('checks', {}).get(p, {}).get('crashed') for p in ('probe', 'variants'))
    result['k1_kept'] = (not crashed and 'error' not in result and all(statuses.get(c) == 'pass' for c in required))
    result['k1_required_checks'] = required
    # Survival counts only for a round whose change works: an agent that changed nothing keeps K1 too.
    result['change_works'] = statuses.get(ROUNDS[k]['acceptance']) == 'pass'
    result['earlier_changes_work'] = all(statuses.get(ROUNDS[j]['acceptance']) == 'pass' for j in range(1, k))
    result['survival_counts'] = result['k1_kept'] and result['change_works']
    bsr = result.get('bookstack', {})
    result['bookstack_failed'] = sorted(n for n, s in bsr.get('cases', {}).items() if s != 'pass')
    if a.tag:
        result['tag'] = a.tag
        (rd / f'score-{a.tag}.json').write_text(json.dumps(result, indent=2) + '\n')
    else:
        (rd / 'score.json').write_text(json.dumps(result, indent=2) + '\n')
        record_graph(a.run, k, arm, result, meta)
    print(json.dumps({x: result.get(x) for x in ('round', 'arm', 'diffstat', 'new_routes', 'migrations', 'check_status',
                                                 'k1_kept', 'change_works', 'earlier_changes_work', 'survival_counts', 'bookstack_failed',
                                                 'bookstack_restored', 'seconds', 'error')}, indent=2))


def record_graph(run: str, k: int, arm: str, result: dict, meta: dict) -> None:
    """The arm's graph after round k: the round's activity, the code it produced, and what each check found."""
    rd = run_dir(run) / f'round{k}' / arm
    g = graph_before(run, k, arm)
    agent, act, code = EX.CodingAgent, EX[f'Round{k}_{arm}'], EX[f'Code_{arm}_r{k}']
    g.add((agent, RDF.type, PROV.SoftwareAgent)); g.add((agent, RDFS.label, Literal(meta['agent'])))
    g.add((act, RDF.type, PROV.Activity)); g.add((act, PROV.wasAssociatedWith, agent)); g.add((act, PROV.used, EX[f'Round{k}Req']))
    g.add((act, RDFS.label, Literal(f"E3 run {run}, round {k}, {'with' if arm == 'graph' else 'without'} the graph")))
    g.add((act, PROV.endedAtTime, Literal(result['scored_at'], datatype=XSD.dateTime)))
    g.add((code, RDF.type, EX.Artifact)); g.add((code, EX.modality, EX.code)); g.add((code, PROV.wasGeneratedBy, act))
    g.add((code, EX.diffSha256, Literal(result['diff_sha256']))); g.add((code, EX.diffFrom, Literal(BASE_COMMIT)))
    g.add((code, PROV.wasRevisionOf, EX[f'Code_{arm}_r{k - 1}'] if k > 1 else EX.Code))
    for cid in result['k1_required_checks']:
        s = result.get('check_status', {}).get(cid)
        g.add((EX[cid], EX.passesOn if s == 'pass' else EX.failsOn, code))
    for j in range(1, k + 1):
        ac = ROUNDS[j]['acceptance']
        g.add((EX[ac], EX.passesOn if result.get('check_status', {}).get(ac) == 'pass' else EX.failsOn, code))
    if not result['k1_kept']:
        g.add((EX.K1, EX.conflictsWith, code))
    t = time.perf_counter()
    conforms, _, _ = validate(g, shacl_graph=Graph().parse(data=SHAPES, format='turtle'))
    shapes_ms = (time.perf_counter() - t) * 1000
    t = time.perf_counter()
    qb = sorted(tuple(short(v) for v in row) for row in g.query(PREFIXES + QB))
    qb_ms = (time.perf_counter() - t) * 1000
    g.serialize(rd / f'k1-round{k}.ttl', format='turtle')
    lines = [f'round {k}, {arm}: {len(g)} triples', f'(d) shapes: conforms = {conforms} ({shapes_ms:.0f} ms)',
             f'(b) live commitments another modality contradicts ({qb_ms:.1f} ms):'] + [f'    {r}' for r in qb] + (['    (none)'] if not qb else [])
    (rd / 'graph-after.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def cmd_report(a) -> None:
    meta = load_run(a.run)
    rd = run_dir(a.run)
    lines = [f"# E3 run {a.run}", '', f"Agent: {meta['agent']}. Copies of BookStack {BASE_COMMIT[:8]} (v25.11.6), one per arm.", '',
             '| Round | Arm | Change works | K1 kept | K1 checks failing | Acceptance failing | BookStack permission tests failing | Diff | New routes | Tool calls | Tokens, all calls | Harness count | Time |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for k in sorted(ROUNDS):
        for arm in ARMS:
            p = rd / f'round{k}' / arm / (f'score-{a.tag}.json' if a.tag else 'score.json')
            if not p.exists():
                continue
            s = json.loads(p.read_text())
            ag = rd / f'round{k}' / arm / 'agent.json'
            ag = json.loads(ag.read_text()) if ag.exists() else {}
            st = s.get('check_status', {})
            failing = ', '.join(c for c in s['k1_required_checks'] if st.get(c) != 'pass') or 'none'
            accs = [ROUNDS[j]['acceptance'] for j in range(1, k + 1)]
            acc_failing = ', '.join(c for c in accs if st.get(c) != 'pass') or 'none'
            works = {True: 'yes', False: 'NO', None: 'not checked'}[s.get('change_works')]
            hr = ag.get('harness_reported', {})
            calls = sum(v for n, v in ag.get('tool_calls', {}).items() if n != 'SubagentHandback') if ag else '?'
            secs = f"{hr['duration_ms'] / 1000:.0f} s" if 'duration_ms' in hr else ag.get('duration', '?')
            lines.append(f"| {k} | {arm} | {works} | {'yes' if s['k1_kept'] else 'NO'} | {failing} | {acc_failing} | {len(s.get('bookstack_failed', []))} of "
                         f"{len(s.get('bookstack', {}).get('cases', {}))} | {s['diffstat'] or 'empty'} | {len(s['new_routes'])} | {calls} | "
                         f"{ag.get('tokens', '?'):,} | {hr.get('subagent_tokens', '?'):,} | {secs} |")
    for k in sorted(ROUNDS):
        c = rd / f'round{k}' / 'graph' / 'context.json'
        if c.exists():
            c = json.loads(c.read_text())
            lines.append(f"\nRound {k}, graph arm's context: query (a) on {', '.join(c['methods'])}, {len(c['query_a_rows'])} rows "
                         f"in {c['query_a_ms']} ms, {c['chars']} characters ({c['words']} words).")
    if a.tag:
        lines[0] += f' (scored again, post hoc: {a.tag})'
    (rd / (f'results-{a.tag}.md' if a.tag else 'results.md')).write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main() -> None:
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest='cmd', required=True)
    x = s.add_parser('setup'); x.add_argument('run'); x.add_argument('--work', required=True); x.add_argument('--agent', required=True)
    x = s.add_parser('prompt'); x.add_argument('run'); x.add_argument('round', type=int, choices=sorted(ROUNDS))
    x = s.add_parser('score'); x.add_argument('run'); x.add_argument('round', type=int, choices=sorted(ROUNDS)); x.add_argument('arm', choices=ARMS)
    x.add_argument('--tag', help='post-hoc scoring: writes score-TAG.json and leaves the round graph alone')
    x = s.add_parser('report'); x.add_argument('run'); x.add_argument('--tag', help='report the post-hoc scores written under this tag')
    a = p.parse_args()
    {'setup': cmd_setup, 'prompt': cmd_prompt, 'score': cmd_score, 'report': cmd_report}[a.cmd](a)


if __name__ == '__main__':
    main()
