# Setup: which BookStack release ARC-Bench's screenshots show

ARC-Bench doesn't state which BookStack release its screenshots show. The paper, the [repository](https://github.com/code-philia/arc-bench/tree/main/arc-bench/bookstack/requirements/reference) and the image files are all silent on it. This folder derives the release from four independent pieces of evidence and checks the result screen by screen.

## 1. Which screenshots

- **What ARC holds:** 19 screenshots of the public BookStack demo, [demo.bookstackapp.com](https://demo.bookstackapp.com), each 3840 pixels wide: 1920 CSS pixels at device scale 2, with a 723-pixel-high viewport.
- **Unchanged since first published:** 17 of the 19 have the same Git blob at today's commit, [`4ea079a`](https://github.com/code-philia/arc-bench/tree/4ea079aba16900d122b2eb1396eec573fc542f18/arc-bench/bookstack/requirements/reference), as in ARC's first public snapshot, [`d50b782`](https://github.com/code-philia/arc-bench/tree/d50b782e5bc07b5819f6a2c09c5ac12c5cb9df17/arc-bench/webapp/requirements/bookstack/reference) of 20 Jul 2026.
  - The two exceptions are `index.png` and `login.png`, replaced later.
  - The blob hashes, from GitHub's tree API, are in [`data/arc-reference-blobs.json`](data/arc-reference-blobs.json).

## 2. When ARC took them

- **How BookStack dates content:** it prints relative times rounded down. So content dated *d* reads "N years ago" from the Nth anniversary of *d* until the day before the (N+1)th. We tested the rounding with Carbon 3.10.3, the library BookStack uses.
- **The exact dates:** the public demo shows them to guests, in each relative time's `title`.
- **The result:** [`data/demo-dates.json`](data/demo-dates.json) pairs eight of those dates with what ARC's screenshots show, and [`scripts/date_window.py`](scripts/date_window.py) intersects them.

| ARC screenshot | Demo content | Exact date (UTC) | ARC shows | So the capture was |
|---|---|---|---|---|
| `index_after_login.png` | Admin updated page "Logging in to the demo site" | 2022-11-08 10:36 | 3 years ago | on or after 2025-11-08 10:36 |
| `shelves.png` | Shelf "Internal Departments" created | 2021-10-17 12:53 | 4 years ago | on or after 2025-10-17 12:53 |
| `shelves.png` | The shelf's update; books "Sales Department" and "Marketing Depertment" created | 2022-05-01 14:08–14:22 | 3 years ago | before 2026-05-01 14:08 |
| `book.png`, `chapter.png`, `shelf.png` | Accounts Department, Pension Providers, Demo Content created | 2021-10-17 | 4 years ago | on or after 2025-10-17 |

**Window: from 2025-11-08 10:36 to 2026-05-01 14:08 UTC.**

## 3. Kong et al.'s timeline

All page numbers are from the PDF of [doi:10.1145/3832196](https://doi.org/10.1145/3832196), arXiv [2602.13723](https://arxiv.org/abs/2602.13723) v6.

- **Received:** 30 Jan 2026 (p24).
- **Model:** every experiment used Gemini 3 Pro (p14), which Google released on 18 Nov 2025.
- **How the inputs were built:** the requirement documents are the experiments' inputs, and their screenshots are part of them. One annotator spent two weeks per system exploring it and writing them, followed by group reviews, about 1,200 hours in all (p12).
- **So:** ARC most plausibly captured in November or early December 2025, and before 30 Jan 2026 at the latest.

## 4. What the demo ran

The demo tracks releases closely. On 16 Nov 2026 it already served v26.09.3, released on 11 Nov.

| Release line | Live on the demo | Fits the evidence? |
|---|---|---|
| [v25.07.3](https://github.com/BookStackApp/BookStack/releases/tag/v25.07.3) | until 9 Nov 2025 | Only on 8–9 Nov 2025 |
| [v25.11](https://github.com/BookStackApp/BookStack/releases/tag/v25.11) to [v25.11.6](https://github.com/BookStackApp/BookStack/releases/tag/v25.11.6) | 9 Nov to 24 Dec 2025 | **Yes: the start of the window, and the weeks around Gemini 3 Pro's release** |
| [v25.12](https://github.com/BookStackApp/BookStack/releases/tag/v25.12) to [v25.12.3](https://github.com/BookStackApp/BookStack/releases/tag/v25.12.3) | 24 Dec 2025 to 30 Jan 2026 | Possible, but later than the inputs were most likely built |
| v25.12.4 and later | after Kong's submission | Within the dates, but after the paper used the screenshots |

## 5. Cross-check against a running v25.11.6

**Method:**
- [`scripts/seed_arc_mirror.php`](scripts/seed_arc_mirror.php) seeds a local v25.11.6 with a mirror of the demo content ARC shows: names, descriptions, owners, comments, drafts, favourites and an admin-only book. It shifts the demo's dates by one year, so relative times read as they did for ARC.
- [`../tools/capture.mjs`](../tools/capture.mjs) captures the same 18 screens at ARC's size, into [`crosscheck/v25.11.6/`](crosscheck/v25.11.6).

**Results:**
- **Text:** we read both sets with OCR ([`scripts/ocr_png.swift`](scripts/ocr_png.swift)) and compared them ([`scripts/ocr_compare.py`](scripts/ocr_compare.py)). 95% of ARC's short lines match ours. Each of the rest is page content, line wrapping from Windows versus Mac fonts, OCR noise, or a sidebar clipped at ARC's viewport. The figures are in [`crosscheck/text-compare-summary.md`](crosscheck/text-compare-summary.md).
- **Images:** side by side, every screen matches: header, breadcrumbs, forms, buttons, icons, sidebars, the comment tabs "2 Comment Threads" and "0 Archived", book cards, and the editor. [`scripts/sidebyside.py`](scripts/sidebyside.py) builds the side-by-side images locally from the downloaded originals.
  - **The editor toolbar:** in ARC's capture it lacks TinyMCE's three "•••" groups. That's TinyMCE's tablet mode, which it chooses when the browser reports iOS or Android. With an Android-tablet user agent (`BS_UA=...` for `capture.mjs`), v25.11.6's toolbar matches ARC's exactly.
  - BookStack's toolbar definition and its TinyMCE (6.8.4) are the same in every release from v25.05.2 to v26.09.3, so the toolbar shows how ARC captured, not which release.
- **What the screens can't settle:** v25.07.3, v25.11.x and v25.12.x render these screens alike. Their view and style diffs are refactoring, date formatting, and features off these screens. So the dates, not the pixels, pick the line.

## Conclusion

- **Most plausible:** the **v25.11** line.
- **Which patch:** its seven patches can't be told apart, so the probe pins the last, **v25.11.6**, which carries the line's fixes.
- **Confirmation:** only Kong et al. could confirm the exact release.

## Reproduce

From the repository root, with BookStack running (`tools/bootstrap-bookstack.sh`):

```bash
python3 -I setup/scripts/date_window.py
```

```bash
python3 -I setup/scripts/fetch_arc_reference.py
```

Then copy `setup/scripts/seed_arc_mirror.php` and `setup/scripts/prepare_capture.php` into `bookstack/storage/`, and run each inside the app container with `php artisan tinker --execute='require "/app/storage/<file>";'`. Then capture:

```bash
BS_EMAIL=... BS_PASSWORD=... node tools/capture.mjs setup/scripts/arc-mirror-urls.json setup/crosscheck/v25.11.6 723
```

`BS_EMAIL` and `BS_PASSWORD` are the local dev admin's, from BookStack's [`dev/docs/development.md`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/dev/docs/development.md).
