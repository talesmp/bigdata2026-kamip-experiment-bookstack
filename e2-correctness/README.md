# E2. Are the extracted decision and its checks correct?

**Reviewer 2's request:** "explain how [you] would assess whether an extracted decision and its attached check are correct, beyond confirming that both exist in the graph".

## The checks: one planted fault per rule

Each fault is a one-line change to BookStack v25.11.6 that breaks exactly one of K1's rules. The patches are in [`faults/`](faults).

| Fault | Changes | Breaks |
|---|---|---|
| [F1](faults/F1.patch) | [`PageController::show`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L140-L142): viewing a page also requires edit rights | C1: recipients can view |
| [F2](faults/F2.patch) | [`PageController::update`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L224): saving a page checks view rights instead of edit rights | C2: recipients can't edit. This is K1's violation itself |
| [F3](faults/F3.patch) | [`PermissionsController::updateForBook`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Permissions/PermissionsController.php#L106): saving a book's permissions checks view rights instead of permission-management rights | C3: only permission managers change permissions |
| [F4](faults/F4.patch) | [`PageController::create`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L54): starting a new page in a book checks view rights instead of create rights | C4: recipients can't create |
| [F5](faults/F5.patch) | [`PageController::destroy`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L321): deleting a page checks view rights instead of delete rights | C5: recipients can't delete |

[`scripts/run_faults.py`](scripts/run_faults.py) does the following:
- installs the checks from `e1-prototype/checks/` into BookStack's test tree;
- plants each fault in turn;
- runs our checks and BookStack's own [permission tests](https://github.com/BookStackApp/BookStack/tree/v25.11.6/tests/Permissions);
- restores the source, and verifies it with `git diff`.

With `--full`, it runs BookStack's whole suite instead. The logs are in [`logs/`](logs).

| Fault | Our checks failing | BookStack's 112 permission tests failing | BookStack's whole suite (1,423 tests) newly failing |
|---|---|---|---|
| None (clean v25.11.6) | 0 of 5 | 0 | None. One test fails without any fault: `ImageTest::test_gif_thumbnail_generation`, unrelated to permissions |
| F1 | C1 only | 6 | 14 |
| F2 | C2 only | 0 | 0 |
| F3 | C3 only | 0 | 0 |
| F4 | C4 only | 5 | 5 |
| F5 | C5 only | 0 | 0 |

What this shows:

- **Each check is sensitive and specific.** It fails on the fault that breaks its own rule, on no other fault, and not on clean code.
- **The project's own tests aren't a full judge.** They catch F1 and F4, but miss F2, F3 and F5, every fault in a request that saves a page, saves permissions or deletes a page. That includes F2, K1's violation in the paper's running example. BookStack's restriction tests open the edit, permission and delete screens as a restricted user, but never submit them. That includes the 35 scenario tests, one per case in [`dev/docs/permission-scenario-testing.md`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/dev/docs/permission-scenario-testing.md).
- **So the check attached to the decision covers what the codebase's tests don't,** on the very commitment the graph records.
- **Limits:**
  - five hand-planted faults, not a mutation-testing tool;
  - one commitment;
  - checks drafted by Claude Code and reviewed by one author (T. M. Paiva), not written by a person (see E1).

## The extraction: scoring against ground truth

A model extracts the commitments that [`e1-prototype/evidence/k1_permissions.png`](../e1-prototype/evidence/k1_permissions.png) states, with bounding boxes, over several samples. The output is scored against [`e1-prototype/evidence/k1_permissions.regions.json`](../e1-prototype/evidence/k1_permissions.regions.json), which the browser recorded, on three things:

- the role named: a commitment for Recipients that allows viewing and rules out creating, updating and deleting;
- each of the four box states, for Recipients and for Everyone Else, including Everyone Else not inheriting;
- the overlap of each predicted region with the true one.

**Claude Sonnet 5.5, 26 Nov 2026:** five samples, each a Claude Code subagent with a fresh context that read only a copy of the screenshot, from a prompt that names neither K1 nor any role. The results are in [`logs/extraction-sonnet-5.5.md`](logs/extraction-sonnet-5.5.md), the samples and the audit in [`extraction/sonnet-5.5/`](extraction/sonnet-5.5/), and the scorer is [`scripts/score_extraction.py`](scripts/score_extraction.py).

- **K1 in all five,** in the model's own words, for example "Recipients of the book may view it but may not create, update or delete within it".
- **All nine box states right in all five:** the four boxes of each row, and Everyone Else not inheriting.
- **Anchors:** every sample anchored K1 to the whole Recipients row, at an overlap (intersection over union) of 0.94 to 0.99 with the true row. Each box, from the model's list of controls, overlaps its true box at 0.49 to 0.74, and 37 of the 40 reach the usual bar of 0.5.
- **Cost:** each session made one tool call, reading the screenshot, in about 12 s, and the harness counted about 61,700 tokens.
- **Limits:** one model, from the vendor whose model also drafted the checks. As in E3's smoke run, the sessions weren't fully isolated: they inherited the working folder and a Claude Code memory index that names the paper but not K1; the audit found no file opened but the screenshot.

## Reproduce

From the repository root, with BookStack running (`tools/bootstrap-bookstack.sh`).

**Once, to prepare BookStack's test database:**

```bash
cd bookstack && podman compose exec app php artisan migrate --database=mysql_testing && podman compose exec app php artisan db:seed --class=DummyContentSeeder --database=mysql_testing
```

**The checks alone:**
1. Copy them into BookStack's test tree:

   ```bash
   mkdir -p bookstack/tests/Probe && cp e1-prototype/checks/*.php bookstack/tests/Probe/
   ```

2. Run them in the app container:

   ```bash
   cd bookstack && podman compose exec -e XDEBUG_MODE=off app php vendor/bin/phpunit tests/Probe
   ```

**The faults, against BookStack's permission tests:**

```bash
python3 -I e2-correctness/scripts/run_faults.py
```

**The faults, against BookStack's whole suite** (about 16 minutes for all five):

```bash
python3 -I e2-correctness/scripts/run_faults.py --full F1 F2 F3 F4 F5
```

Use `docker compose` in place of `podman compose` if you run Docker.
