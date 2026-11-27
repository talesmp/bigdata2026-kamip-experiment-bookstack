# E1. From a real UI image to a checked decision

**Reviewer 2's request:** "a small end-to-end prototype that extracts a decision from a real mockup and checks it against modified code".

**The decision, K1: recipients can only view a shared book.** In BookStack v25.11.6 terms:
- a book is shared with a role, "Recipients", through its book-level permissions;
- the role has View on, and Create, Update and Delete off;
- everyone else has no access.

The role may view and edit all content, and create and delete pages, at role level, so only the book-level setting keeps recipients to viewing.

## The artifacts

| Artifact | File | What it holds |
|---|---|---|
| Requirement R1 | [`requirements/R1-sharing.md`](requirements/R1-sharing.md) | An owner can share a book with a role. **It doesn't say what recipients may do**, so K1 is a gap, as in the paper's running example |
| Real screenshot | [`evidence/k1_permissions.png`](evidence/k1_permissions.png) | BookStack v25.11.6's own Permissions screen for the "Team Handbook" book, at 1920 × 1080 CSS pixels and device scale 2. K1 shows only as box states; no text on the screen states it |
| Ground truth | [`evidence/k1_permissions.regions.json`](evidence/k1_permissions.regions.json) | Each role row's bounding box and each box's state, read from the page's DOM, in screenshot pixels |
| Context | [`evidence/k1_book.png`](evidence/k1_book.png) | The shared book's page |
| Decision graph | [`graph/k1.ttl`](graph/k1.ttl) | K1 as a fragment of the paper's decision graph, in the vocabulary of its Fig. 1 and Fig. 2 (245 triples) |
| Checks | [`checks/K1RecipientsCanOnlyViewTest.php`](checks/K1RecipientsCanOnlyViewTest.php) | C1 to C5, PHPUnit tests in BookStack's own style |

**Scenario script:** [`scripts/setup_k1_scenario.php`](scripts/setup_k1_scenario.php) creates the role and the book.

**Screenshot capture:** run [`../tools/capture.mjs`](../tools/capture.mjs) with [`scripts/permission-regions.js`](scripts/permission-regions.js), which records the regions.

## The graph

In [`graph/k1.ttl`](graph/k1.ttl), built by [`scripts/build_k1_graph.py`](scripts/build_k1_graph.py) from the files above, K1:

- refines R1, through a `TextSpan` anchored in the requirement file by its SHA-256;
- is evidenced by four `ImageRegion`s on the screenshot, also pinned by SHA-256: the Recipients row, and its Create, Update and Delete boxes, which are off;
- rejects the alternative "recipients can edit". No reason is recorded, because none is stated anywhere;
- constrains eight code entities, each linked to its line at v25.11.6:
  - [`PageController::show`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L138)
  - [`PageController::edit`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L197)
  - [`PageController::update`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L218)
  - [`PageController::create`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L46)
  - [`PageController::showDelete`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L273)
  - [`PageController::destroy`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L318)
  - [`PermissionsController::showForBook`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Permissions/PermissionsController.php#L88)
  - [`PermissionsController::updateForBook`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Permissions/PermissionsController.php#L103)
- is verified by C1 to C5. Each check records the code it runs on, its provenance, and the planted faults it fails and passes on (see E2).

K1 itself was entered by hand from the screenshot, as the reference that a model's extraction is scored against, and its provenance says so.

## The checks

They use BookStack's own test helpers, [`tests/TestCase.php`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/tests/TestCase.php) and [`tests/Helpers/`](https://github.com/BookStackApp/BookStack/tree/v25.11.6/tests/Helpers), and run with its PHPUnit set-up.

- **C1:** a recipient can view a page of the shared book.
- **C2:** a recipient can't open the editor for that page, or save an edit to it, and the page stays unchanged.
- **C3:** a recipient can't open or save the book's permissions. As a control, an admin can make the same change.
- **C4:** a recipient can't create a page in the book, not even a draft.
- **C5:** a recipient can't open the delete screen for a page of the book, or delete it, and the page stays.

Together they cover the four boxes of the Recipients row: View on (C1), and Create (C4), Update (C2) and Delete (C5) off. C3 covers who may change those boxes. They don't cover restoring an old revision, drafts, or the API.

**Provenance:** Claude Code (Anthropic) drafted them from K1 alone, before any agent change: C1 to C3 on 16 Nov 2026, and C4 and C5 on 25 Nov 2026. One of the authors (T. M. Paiva) reviewed all five and approved them as drafted on 25 Nov 2026, and the graph records both the drafting and the review. The coding agent in E3 never sees them, so they stay independent of its code (property P3 in the paper).

**Against modified code:** on clean v25.11.6 all five pass, in three runs out of three (18 assertions). On code modified to break K1, C2 fails. This is fault F2 in E2, where saving a page checks view rights instead of edit rights.

## The paper's Fig. 2, run on the graph

[`scripts/validate_graph.py`](scripts/validate_graph.py) runs Fig. 2's queries and SHACL shapes as printed, with rdflib 7.6.0 and pyshacl 0.40.2. It only adds the omitted prefixes, and puts the code entity an agent would edit in place of query (a)'s `:share`. The output is in [`logs/graph-validation.txt`](logs/graph-validation.txt).

| Fig. 2 | Result |
|---|---|
| (d) SHACL shapes | The graph conforms. Without K1's checks, or without the checks' provenance, it doesn't, as intended |
| (a) before editing `PageController::update` | K1, with C1 to C5 and its four screenshot regions |
| (b) conflicts across modalities | None, as expected before any change |
| (c) gaps | K1, since only the screenshot states it |

**The model's extraction:** given only the screenshot, Claude Sonnet 5.5 stated K1 in each of five fresh sessions and read all nine box states right. It's scored in [E2](../e2-correctness/README.md#the-extraction-scoring-against-ground-truth).

## Reproduce

From the repository root, with BookStack running (`tools/bootstrap-bookstack.sh`):

1. Copy `e1-prototype/scripts/setup_k1_scenario.php` to `bookstack/storage/`, and run it in the app container with `php artisan tinker --execute='require "/app/storage/setup_k1_scenario.php";'`.
2. Capture the screenshot and its regions:

   ```bash
   BS_REGIONS_JS=e1-prototype/scripts/permission-regions.js BS_EMAIL=... BS_PASSWORD=... node tools/capture.mjs e1-prototype/scripts/k1-urls.json e1-prototype/evidence 1080
   ```

3. Build the graph:

   ```bash
   python3 -I e1-prototype/scripts/build_k1_graph.py
   ```

4. Validate it, with a Python that has rdflib and pyshacl:

   ```bash
   python3 -I e1-prototype/scripts/validate_graph.py
   ```
