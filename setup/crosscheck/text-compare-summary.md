# Text cross-check: ARC-Bench screenshots against BookStack v25.11.6

OCR (macOS Vision) of each ARC screenshot and of our capture of the same screen; "short lines" are lines of 2 to 70 characters, which are mostly interface text. A line matches if it occurs in, or is at least 80% similar to a line of, the other capture. The per-line detail stays out of this repo because it quotes ARC's images; `setup/scripts/ocr_compare.py` regenerates it.

| Screen | ARC lines | ARC lines not in ours | Our lines | Our lines not in ARC |
|---|---|---|---|---|
| book | 51 | 1 | 54 | 1 |
| books | 66 | 2 | 68 | 4 |
| chapter | 40 | 0 | 43 | 2 |
| create_book | 18 | 0 | 18 | 0 |
| create_chapter | 14 | 1 | 17 | 1 |
| create_shelf | 34 | 3 | 34 | 3 |
| delete_book | 12 | 0 | 12 | 0 |
| delete_draft | 11 | 1 | 14 | 0 |
| delete_shelves | 12 | 1 | 13 | 0 |
| edit_book | 23 | 1 | 22 | 1 |
| edit_shelve | 30 | 0 | 33 | 3 |
| favourites | 12 | 0 | 12 | 0 |
| index_after_login | 51 | 1 | 52 | 2 |
| login | 12 | 2 | 10 | 1 |
| page | 54 | 11 | 53 | 10 |
| page_draft | 12 | 0 | 12 | 0 |
| shelf | 36 | 1 | 36 | 1 |
| shelves | 47 | 1 | 48 | 1 |

**Total:** ARC 535 short lines, 26 unmatched (5%); ours 551, 30 unmatched (5%)

Every unmatched line is one of: page content (lorem text, view history, an admin-only activity), line wrapping from Windows versus Mac fonts, OCR noise, or a sidebar clipped at ARC's viewport.
