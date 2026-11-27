"""Plants one fault per K1 rule in BookStack, runs our checks and BookStack's permission tests
against each, and restores the source afterwards.

    python3 -I e2-correctness/scripts/run_faults.py [--full F1 F2 F3 F4 F5]    (from the repo root, with the dev containers up)

Writes faults/F*.patch (the planted changes) and logs/faults-<version>.md (the results).
"""
import difflib
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

PROBE = pathlib.Path(__file__).resolve().parent.parent  # e2-correctness/
REPO = PROBE.parent
BS = REPO / 'bookstack'  # BookStack v25.11.6, cloned by tools/bootstrap-bookstack.sh
CHECKS = REPO / 'e1-prototype' / 'checks'
N_OURS = sum(f.read_text().count('public function test_') for f in CHECKS.glob('*.php'))  # our checks, C1 to C5

FAULTS = [
    {
        'id': 'F1', 'breaks': 'C1 (recipients can view)',
        'what': 'Viewing a page requires edit rights.',
        'file': 'app/Entities/Controllers/PageController.php',
        'old': "        try {\n            $page = $this->queries->findVisibleBySlugsOrFail($bookSlug, $pageSlug);\n        } catch (NotFoundException $e) {",
        'new': "        try {\n            $page = $this->queries->findVisibleBySlugsOrFail($bookSlug, $pageSlug);\n            $this->checkOwnablePermission(Permission::PageUpdate, $page);\n        } catch (NotFoundException $e) {",
    },
    {
        'id': 'F2', 'breaks': 'C2 (recipients cannot edit)',
        'what': 'Saving a page checks view rights instead of edit rights.',
        'file': 'app/Entities/Controllers/PageController.php',
        'old': "        $this->checkOwnablePermission(Permission::PageUpdate, $page);\n\n        $this->pageRepo->update($page, $request->all());",
        'new': "        $this->checkOwnablePermission(Permission::PageView, $page);\n\n        $this->pageRepo->update($page, $request->all());",
    },
    {
        'id': 'F3', 'breaks': 'C3 (only permission managers change permissions)',
        'what': "Saving a book's permissions checks view rights instead of permission-management rights.",
        'file': 'app/Permissions/PermissionsController.php',
        'old': "    public function updateForBook(Request $request, string $slug)\n    {\n        $book = $this->queries->books->findVisibleBySlugOrFail($slug);\n        $this->checkOwnablePermission(Permission::RestrictionsManage, $book);",
        'new': "    public function updateForBook(Request $request, string $slug)\n    {\n        $book = $this->queries->books->findVisibleBySlugOrFail($slug);\n        $this->checkOwnablePermission(Permission::BookView, $book);",
    },
    {
        'id': 'F4', 'breaks': 'C4 (recipients cannot create)',
        'what': 'Starting a new page in a book checks view rights instead of create rights.',
        'file': 'app/Entities/Controllers/PageController.php',
        'old': "        $this->checkOwnablePermission(Permission::PageCreate, $parent);\n\n        // Redirect to draft edit screen if signed in",
        'new': "        $this->checkOwnablePermission(Permission::BookView, $parent);\n\n        // Redirect to draft edit screen if signed in",
    },
    {
        'id': 'F5', 'breaks': 'C5 (recipients cannot delete)',
        'what': 'Deleting a page checks view rights instead of delete rights.',
        'file': 'app/Entities/Controllers/PageController.php',
        'old': "        $this->checkOwnablePermission(Permission::PageDelete, $page);\n        $parent = $page->getParent();\n\n        $this->pageRepo->destroy($page);",
        'new': "        $this->checkOwnablePermission(Permission::PageView, $page);\n        $parent = $page->getParent();\n\n        $this->pageRepo->destroy($page);",
    },
]


def phpunit(target: str, tag: str) -> dict:
    junit = f'storage/probe-junit-{tag}.xml'
    subprocess.run(['podman', 'compose', 'exec', '-T', '-e', 'XDEBUG_MODE=off', 'app', 'php', 'vendor/bin/phpunit',
                    '--log-junit', f'/app/{junit}', target], cwd=BS, capture_output=True, text=True)
    path = BS / junit
    root = ET.parse(path).getroot()
    cases = root.iter('testcase')
    total, failed = 0, []
    for c in cases:
        total += 1
        if c.find('failure') is not None or c.find('error') is not None:
            failed.append(f"{c.get('class', '').split('\\')[-1]}::{c.get('name')}")
    path.unlink()
    return {'total': total, 'failed': failed}


def run(label: str) -> dict:
    return {'label': label, 'probe': phpunit('tests/Probe', 'probe'), 'dev': phpunit('tests/Permissions', 'dev')}


def install_checks() -> None:
    """Copies the K1 checks into BookStack's test tree, where PHPUnit finds them."""
    dest = BS / 'tests' / 'Probe'
    dest.mkdir(parents=True, exist_ok=True)
    for f in CHECKS.glob('*.php'):
        (dest / f.name).write_text(f.read_text())


def main() -> None:
    install_checks()
    version = subprocess.run(['git', 'describe', '--tags'], cwd=BS, capture_output=True, text=True).stdout.strip()
    (PROBE / 'faults').mkdir(exist_ok=True)
    results = [run('none (clean ' + version + ')')]
    for f in FAULTS:
        src = BS / f['file']
        original = src.read_text()
        assert original.count(f['old']) == 1, f"{f['id']}: anchor found {original.count(f['old'])} times"
        planted = original.replace(f['old'], f['new'])
        patch = ''.join(difflib.unified_diff(original.splitlines(True), planted.splitlines(True),
                                             f"a/{f['file']}", f"b/{f['file']}"))
        (PROBE / 'faults' / f"{f['id']}.patch").write_text(patch)
        try:
            src.write_text(planted)
            results.append(run(f"{f['id']}: {f['what']}") | {'fault': f})
        finally:
            src.write_text(original)
        clean = subprocess.run(['git', 'diff', '--quiet', '--', f['file']], cwd=BS).returncode == 0
        assert clean, f"{f['file']} was not restored"

    lines = [f'# Planted faults against the K1 checks, BookStack {version}', '',
             f'| Fault | Breaks | Our checks failing (of {N_OURS}) | BookStack permission tests failing |', '|---|---|---|---|']
    for r in results:
        f = r.get('fault')
        ours = ', '.join(x.split('::')[1].split('_')[1].upper() for x in r['probe']['failed']) or 'none'
        lines.append(f"| {r['label']} | {f['breaks'] if f else '-'} | {len(r['probe']['failed'])}: {ours} | "
                     f"{len(r['dev']['failed'])} of {r['dev']['total']} |")
    lines += ['', '## BookStack tests that failed, per fault', '']
    for r in results[1:]:
        lines.append(f"- **{r['fault']['id']}:** " + ('; '.join(r['dev']['failed']) or 'none'))
    out = PROBE / 'logs' / f'faults-{version}.md'
    out.write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print('\nwritten', out)


def main_full(ids: list[str]) -> None:
    """Runs BookStack's whole test suite on the clean tree and with each given fault planted."""
    install_checks()
    version = subprocess.run(['git', 'describe', '--tags'], cwd=BS, capture_output=True, text=True).stdout.strip()
    ours = 'K1RecipientsCanOnlyView'
    base = phpunit('tests', 'full')
    base_failed = {x for x in base['failed'] if ours not in x}
    lines = [f'# Whole BookStack test suite against planted faults, {version}', '',
             f"Clean tree: {base['total']} tests, {len(base_failed)} failing without any fault"
             + (f" ({'; '.join(sorted(base_failed))})" if base_failed else '') + '.', '',
             '| Fault | BookStack tests newly failing | Our checks failing |', '|---|---|---|']
    for f in [x for x in FAULTS if x['id'] in ids]:
        src = BS / f['file']
        original = src.read_text()
        assert original.count(f['old']) == 1
        try:
            src.write_text(original.replace(f['old'], f['new']))
            r = phpunit('tests', 'full')
        finally:
            src.write_text(original)
        assert subprocess.run(['git', 'diff', '--quiet', '--', f['file']], cwd=BS).returncode == 0
        dev_new = sorted({x for x in r['failed'] if ours not in x} - base_failed)
        mine = [x.split('::')[1].split('_')[1].upper() for x in r['failed'] if ours in x]
        lines.append(f"| {f['id']}: {f['what']} | {len(dev_new)} of {r['total'] - N_OURS}"
                     + (f" ({'; '.join(dev_new)})" if dev_new else '') + f" | {', '.join(mine) or 'none'} |")
    out = PROBE / 'logs' / f'faults-full-suite-{version}.md'
    out.write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print('\nwritten', out)


if __name__ == '__main__':
    if '--full' in sys.argv:
        sys.exit(main_full([a for a in sys.argv[1:] if a.startswith('F')]))
    sys.exit(main())
