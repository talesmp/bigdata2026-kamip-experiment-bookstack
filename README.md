# Decision-graph probe on BookStack (KAMIP 2026 camera-ready)

This repository holds the artifacts and proofs behind the experiments added to our KAMIP 2026 paper, *The Missing Complement: A Multimodal Decision Graph for Knowledge-Augmented Agentic Round-Trip Engineering*, in answer to its reviewers. It keeps only what we made. Everything else is referenced at a pinned version.

Claude Code (Anthropic) was used to draft the scripts, checks and documentation in this repository and to run the experiments, under T. M. Paiva's direction. The author chose the design, the subject and the models, reviewed and approved the checks and requirements, and takes responsibility for the content.

## Sources

The probe rests on two upstream sources:

- **ARC-Bench's BookStack reference screenshots:** [code-philia/arc-bench, `arc-bench/bookstack/requirements/reference`](https://github.com/code-philia/arc-bench/tree/main/arc-bench/bookstack/requirements/reference), pinned at [`4ea079a`](https://github.com/code-philia/arc-bench/tree/4ea079aba16900d122b2eb1396eec573fc542f18/arc-bench/bookstack/requirements/reference).
  - They come from Kong et al., *Compiling Large Multi-modal Requirement Documents into Runnable Software Systems: From an Agentic Test-Driven Perspective*, Proc. ACM Softw. Eng. 3 (ISSTA), 2026, <https://doi.org/10.1145/3832196>.
  - BookStack is one of the six web systems in their benchmark (Table 1).
- **BookStack v25.11.6:** [release page](https://github.com/BookStackApp/BookStack/releases/tag/v25.11.6), commit `8fcd3b24b327660de884b11b1a8c23c52ad00038`, MIT license.
  - It's the last patch of the release line that best fits ARC's screenshots and dates (Kong et al., 2026, <https://doi.org/10.1145/3832196>). The evidence is in [`setup/`](setup/README.md).

## Experiments

Each answers one of Reviewer 2's requests. The running decision is **K1, "recipients can only view"**: a book shared with a role of recipients is view-only for them.

| | Question | What's here | Status |
|---|---|---|---|
| [E1](e1-prototype/README.md) | Can a decision be extracted from a real UI image and checked against modified code? | A real Permissions screenshot that states K1 only through its box states, its ground-truth regions, a requirement that is silent on K1, K1's decision graph, and checks C1 to C5 | Done: given only the screenshot, Claude Sonnet 5.5 states K1 in 5 of 5 samples |
| [E2](e2-correctness/README.md) | Are the extracted decision and its checks correct, beyond both existing in the graph? | Planted faults that each break one rule, run against our checks and against BookStack's own tests | Done: the checks against planted faults, the extraction against the true regions |
| [E3](e3-rounds/README.md) | Does the decision survive several rounds of code changes, and at what time and token cost? | The design, a harness, a smoke run and the counted runs | Done with Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5 in Claude Code: 54 sessions. Other vendors' models are left for future work |

**Headline:**
- each of C1 to C5 fails only on the fault that breaks its own rule;
- BookStack's own 1,423 tests miss three of the five faults: a recipient saving an edit (F2, K1's violation in the paper's running example), changing the book's permissions (F3), or deleting a page (F5);
- K1 survived every round of every run, with and without the graph, so the rounds measure the graph's cost, not its protection.

## Layout

```
setup/            evidence for which BookStack release ARC-Bench's screenshots show
e1-prototype/     E1: screenshot -> decision graph -> checks
e2-correctness/   E2: planted faults, against our checks and BookStack's suites
e3-rounds/        E3: design, harness, a smoke run and the counted runs
tools/            bootstrap-bookstack.sh (clone at the tag and start), capture.mjs (headless Chrome screenshots)
```

## Reproducing

**Prerequisites:**
- git, and Podman or Docker;
- Node 22 or later, for `tools/capture.mjs`, with Google Chrome;
- Python 3.11 or later, with `rdflib` and `pyshacl` for E1's validation;
- macOS, only for the Vision OCR script in `setup/`.

**Steps:**
1. Run `tools/bootstrap-bookstack.sh`. It clones BookStack v25.11.6 into `bookstack/` and starts its own development containers at `http://localhost:8080`.
2. Follow each folder's README.

## Not stored here, and why

- **BookStack's code:** cloned at the tag by `tools/bootstrap-bookstack.sh`. Code is cited by line, for example [`PageController::update`](https://github.com/BookStackApp/BookStack/blob/v25.11.6/app/Entities/Controllers/PageController.php#L218).
- **ARC-Bench's screenshots:** they carry no license, so they are linked. `setup/scripts/fetch_arc_reference.py` downloads them for local comparison only, and the `.gitignore` keeps anything built from them out of the repository.

## License

[MIT](LICENSE). The authors chose to keep the same level of licensing as BookStack, the repository this research uses.
