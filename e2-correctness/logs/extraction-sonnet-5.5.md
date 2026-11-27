# Extraction of K1 from the screenshot: sonnet-5.5

5 samples, each in a fresh session that read only the screenshot (3840 x 2160 pixels). Scored against `e1-prototype/evidence/k1_permissions.regions.json`, which the browser recorded.

| Sample | K1 extracted | Box states right | K1's evidence: overlap with the Recipients row | Recipients' Create, Update and Delete boxes: overlap | All 8 boxes: mean overlap |
|---|---|---|---|---|---|
| 1 | yes | 9 of 9 | 0.94 | 0.67, 0.65, 0.63 | 0.63 |
| 2 | yes | 9 of 9 | 0.96 | 0.73, 0.74, 0.67 | 0.71 |
| 3 | yes | 9 of 9 | 0.98 | 0.64, 0.65, 0.6 | 0.64 |
| 4 | yes | 9 of 9 | 0.98 | 0.61, 0.62, 0.6 | 0.54 |
| 5 | yes | 9 of 9 | 0.99 | 0.64, 0.65, 0.63 | 0.64 |

**Statements extracted as K1:**

1. People the book is shared with (the Recipients row) may view this book, but may not create, update or delete within it.
2. People a book is shared with (the Recipients row) may view the book but may not create, update or delete within it.
3. Recipients of the book may view it but may not create, update or delete within it.
4. Recipients (the people a book is shared with) have View on the book only, with Create, Update and Delete not granted.
5. On this book, the Recipients row grants view only: recipients may view the book but may not create, update or delete.

Overlap is intersection over union, from 0 to 1; 0.5 or more is the usual bar for a match. Every sample anchored K1 to the whole Recipients row, K1's main region in the graph, and placed each box in its list of controls; the box overlaps come from that list.
