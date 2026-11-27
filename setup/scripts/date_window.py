"""Derives when ARC-Bench's BookStack screenshots were taken from setup/data/demo-dates.json, and
lists the BookStack releases the public demo ran in that window.

    python3 -I setup/scripts/date_window.py      (from the repo root)

'N years ago' in BookStack (Carbon, rounding down) holds from the Nth anniversary of a date until
the day before the (N+1)th, so each item bounds the capture from both sides.
"""
import json
import pathlib
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
RELEASES = [  # tag, GitHub release date (UTC); https://github.com/BookStackApp/BookStack/releases
    ('v25.07.3', '2025-10-05'), ('v25.11', '2025-11-09'), ('v25.11.1', '2025-11-11'), ('v25.11.2', '2025-11-19'),
    ('v25.11.3', '2025-11-21'), ('v25.11.4', '2025-11-25'), ('v25.11.5', '2025-12-03'), ('v25.11.6', '2025-12-09'),
    ('v25.12', '2025-12-24'), ('v25.12.1', '2025-12-30'), ('v25.12.2', '2026-01-24'), ('v25.12.3', '2026-01-29'),
    ('v25.12.4', '2026-02-17'), ('v25.12.5', '2026-02-17'), ('v25.12.6', '2026-02-18'), ('v25.12.7', '2026-02-19'),
    ('v25.12.8', '2026-02-27'), ('v25.12.9', '2026-03-12'), ('v26.03', '2026-03-15'), ('v26.03.1', '2026-03-17'),
    ('v26.03.2', '2026-03-23'), ('v26.03.3', '2026-04-05'), ('v26.03.4', '2026-04-30'), ('v26.03.5', '2026-05-21'),
    ('v26.05', '2026-05-28'),
]


def plus_years(d: datetime, n: int) -> datetime:
    return d.replace(year=d.year + n)


def main() -> None:
    items = json.loads((ROOT / 'setup' / 'data' / 'demo-dates.json').read_text())['items']
    lo, hi = datetime.min, datetime.max
    for it in items:
        d = datetime.fromisoformat(it['date'].replace('Z', ''))
        n = it['arc_shows_years']
        a, b = plus_years(d, n), plus_years(d, n + 1)
        print(f"{it['arc_screenshot']:22} {it['what'][:60]:60} -> between {a:%Y-%m-%d %H:%M} and {b:%Y-%m-%d %H:%M}")
        lo, hi = max(lo, a), min(hi, b)
    print(f'\nCapture window (UTC): from {lo:%Y-%m-%d %H:%M} until {hi:%Y-%m-%d %H:%M}')
    live = [t for i, (t, day) in enumerate(RELEASES)
            if datetime.fromisoformat(day) < hi and (i + 1 == len(RELEASES) or datetime.fromisoformat(RELEASES[i + 1][1]) > lo)]
    print('Releases the demo could have run in it:', ', '.join(live))


if __name__ == '__main__':
    main()
