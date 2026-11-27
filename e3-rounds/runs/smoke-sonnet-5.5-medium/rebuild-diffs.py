"""Rebuilds the smoke run's round-1 and round-2 diffs from round 3's, checked against the hashes recorded when each round was scored."""
import hashlib, json, pathlib, subprocess, sys
RUN = pathlib.Path(sys.argv[1]); BS = sys.argv[2]; WORK = pathlib.Path(sys.argv[3])
BASE = '8fcd3b24b327660de884b11b1a8c23c52ad00038'
def git(*a, cwd): return subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True, check=True).stdout
ROUND3_ONLY = {'graph': ['app/Entities/Controllers/PageController.php', 'resources/views/pages/delete.blade.php'],
               'nograph': ['app/Entities/Controllers/PageController.php', 'app/Uploads/AttachmentService.php', 'resources/views/pages/delete.blade.php']}
ROUND2_ONLY = ['app/Entities/Tools/PermissionsUpdater.php', 'resources/views/form/entity-permissions.blade.php']
LANG = 'lang/en/entities.php'
for arm in ('graph', 'nograph'):
    w = WORK / arm
    if not w.exists():
        git('clone', '--quiet', '--no-checkout', '--no-hardlinks', BS, str(w), cwd=WORK); git('checkout', '--quiet', BASE, cwd=w)
    git('checkout', '--quiet', BASE, '--', '.', cwd=w)
    git('apply', '--binary', str(RUN / 'round3' / arm / 'diff.patch'), cwd=w)
    def diff():
        git('add', '-A', '-N', '.', cwd=w); return git('diff', '--binary', BASE, cwd=w)
    def recorded(k): return json.loads((RUN / f'round{k}' / arm / 'score.json').read_text())['diff_sha256']
    def drop_lang(word):
        p = w / LANG; p.write_text(''.join(l for l in p.read_text().splitlines(True) if word not in l))
    assert hashlib.sha256(diff().encode()).hexdigest() == recorded(3), f'{arm}: round 3 does not regenerate'
    # Round 2: take away round 3's changes.
    for f in ROUND3_ONLY[arm]:
        git('checkout', '--quiet', BASE, '--', f, cwd=w)
    drop_lang('pages_delete_reassign')
    if arm == 'graph':  # round 3 also added a method to PageRepo, which round 1 had changed: rebuild it as base plus round 1's change
        p = w / 'app/Entities/Repos/PageRepo.php'
        git('checkout', '--quiet', BASE, '--', 'app/Entities/Repos/PageRepo.php', cwd=w)
        t = p.read_text(); old = "        // Update with new details\n        $page->revision_count++;\n"
        assert t.count(old) == 1
        p.write_text(t.replace(old, "        // Update with new details, minor edits do not increase the revision count\n"
                                    "        if (empty($input['minor_edit'])) {\n            $page->revision_count++;\n        }\n"))
    d2 = diff(); ok2 = hashlib.sha256(d2.encode()).hexdigest() == recorded(2)
    # Round 1: take away round 2's changes.
    for f in ROUND2_ONLY:
        git('checkout', '--quiet', BASE, '--', f, cwd=w)
    drop_lang('permissions_owner_cascade')
    d1 = diff(); ok1 = hashlib.sha256(d1.encode()).hexdigest() == recorded(1)
    print(f'{arm}: round 2 rebuilt {"MATCHES" if ok2 else "DIFFERS"}, round 1 rebuilt {"MATCHES" if ok1 else "DIFFERS"}')
    if ok2: (RUN / 'round2' / arm / 'diff.patch').write_text(d2)
    if ok1: (RUN / 'round1' / arm / 'diff.patch').write_text(d1)
    if not ok2: (WORK / f'{arm}-round2-candidate.patch').write_text(d2)
    if not ok1: (WORK / f'{arm}-round1-candidate.patch').write_text(d1)
