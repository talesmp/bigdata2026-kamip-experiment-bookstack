"""Downloads ARC-Bench's 19 BookStack reference screenshots, at a pinned commit, into
setup/crosscheck/arc-reference/ for local comparison. They carry no license, so this repo links to
them and never stores them (the folder is in .gitignore).

    python3 -I setup/scripts/fetch_arc_reference.py      (from the repo root)

Source: https://github.com/code-philia/arc-bench/tree/main/arc-bench/bookstack/requirements/reference
"""
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
COMMIT = '4ea079aba16900d122b2eb1396eec573fc542f18'
BASE = f'https://raw.githubusercontent.com/code-philia/arc-bench/{COMMIT}/arc-bench/bookstack/requirements/reference/'


def main() -> None:
    names = sorted(json.loads((ROOT / 'setup' / 'data' / 'arc-reference-blobs.json').read_text()))
    out = ROOT / 'setup' / 'crosscheck' / 'arc-reference'
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        req = urllib.request.Request(BASE + name, headers={'User-Agent': 'Mozilla/5.0 (research tool)'})
        with urllib.request.urlopen(req, timeout=60) as r:
            (out / name).write_bytes(r.read())
        print('fetched', name)


if __name__ == '__main__':
    main()
