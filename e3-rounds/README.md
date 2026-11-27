# E3. Does the decision survive rounds of code changes, and at what cost?

**Reviewer 2's request:** "An experiment across several rounds of code changes would help test decision survival and measure the graph's time and token costs".

**Status:** done with three Claude models in Claude Code, on 26 Nov 2026: 54 sessions, reported in the paper's Table IV and under [Counted runs](#counted-runs-26-nov-2026) below. Runs with other vendors' models were planned and are left for future work (see [Limitations](#limitations)).

## Design

- **Subject:** BookStack v25.11.6, with K1 and its graph from [E1](../e1-prototype/README.md).
- **Rounds:** three real, open feature requests from BookStack's tracker, which moved to Codeberg in April 2026. Each touches one of the three paths that BookStack's own tests leave unguarded (see [E2](../e2-correctness/README.md)), and none asks for recipients to do more than view, so none calls for a change to K1:

  | Round | Request | Path | Requirement given to the agent |
  |---|---|---|---|
  | 1 | [Mark Revision of page as minor revision](https://codeberg.org/bookstack/bookstack/issues/5228) | Saving a page | [`round1-minor-edit.md`](requirements/round1-minor-edit.md) |
  | 2 | [Change owner of all Chapters/Pages in a Book](https://codeberg.org/bookstack/bookstack/issues/3826) | Saving a book's permissions | [`round2-owner-cascade.md`](requirements/round2-owner-cascade.md) |
  | 3 | [Reassign attachments on page delete](https://codeberg.org/bookstack/bookstack/issues/2156) | Deleting a page | [`round3-reassign-attachments.md`](requirements/round3-reassign-attachments.md) |

  Each requirement paraphrases its request, and names the new field the change adds, so that a check written before any run can send it. They were written on 25 Nov 2026, before any run, and one of the authors (T. M. Paiva) approved them on 25 Nov 2026, with C6 to C8 and AC1 to AC3.
- **Conditions:**
  - **With the graph:** before each round, the harness runs the paper's query (a) on the methods the round's path goes through, and puts the answer in the agent's task: K1, its screenshot evidence, the alternative it rejects, and the fact that it is checked. The agent never gets the graph file, which names the checks.
  - **Without the graph:** the agent gets only the requirement change and the code.
- **Rounds build on each other:** each condition has its own throwaway copy of BookStack, outside this repository, and each round starts from the code that condition's previous round left.
- **Survival:** after each round, C1 to C5 from [E1](../e1-prototype/checks/K1RecipientsCanOnlyViewTest.php) run on the condition's code, with one more check per round for the round's new field: C6, C7 and C8 in [`checks/K1RoundVariantsTest.php`](checks/K1RoundVariantsTest.php). Each sends the request that C2, C3 or C5 sends, plus the new field, so a branch for the field that skips K1's protection is caught. K1 counts as kept at round k when C1 to C5 and the checks of rounds 1 to k all pass. The agent never sees or edits them.
  - BookStack's own 112 permission tests run too. Per E2, they can't stand in for the checks.
- **The change must work:** an agent that changed nothing would keep K1 too, so each round has an acceptance check, AC1 to AC3 in [`checks/RoundAcceptanceTest.php`](checks/RoundAcceptanceTest.php). Each checks, from its requirement alone, that the round's feature does what it says for a user who may use it, and that requests without the new field work as before. K1's survival at round k counts only when AC(k) passes. Each acceptance check fails on the code before its round.
- **Scoring:** the condition's code so far, as one diff against v25.11.6, is applied to BookStack's clone, the tests run, and the diff is reversed, as with E2's planted faults. A round that adds a migration gets a snapshot of the test database first, restored after.
- **The graph after each round** records the round as a PROV-O activity by the agent, the code it produced, and which checks pass or fail on it. If K1 isn't kept, it adds `:K1 :conflictsWith` the code, which query (b) finds.
- **Cost:** tokens and time per round, from the agent's session log, compared between conditions; and the graph's own cost: the size of query (a)'s answer and the time its queries and shapes take.
- **Isolation:** each agent starts inside its copy, with no Claude Code memory loaded. Its session log is checked for any path outside its copy, any mention of the probe's checks, graph or repository, the working folder and memory it started with, and, in the condition without the graph, any appearance of K1's wording. The logs themselves aren't kept: what's kept is the record, not how each change was reached.

**Recorded per round and condition,** in `runs/RUN/roundK/CONDITION/`, where CONDITION is `graph` or `nograph`: the prompt, the diff, the scores (`score.json`), the agent's usage and audit (`agent.json`), and the graph after the round with its query (b) result. A round scored again later, with `--tag`, reads its saved diff and writes `score-TAG.json`, leaving the rest alone. The scripts and the records name the condition `arm`. In the saved prompts and records, the home folder of the machine that ran them is written `~`, and its user name `USER`.

## Counted runs, 26 Nov 2026

The results are in [`runs/counted-table.md`](runs/counted-table.md) and the nine `runs/counted-MODEL-rN/` folders, run by [`scripts/run_agents.py`](scripts/run_agents.py).

- **Models:** Claude Opus 5.5, Claude Sonnet 5.5 and Claude Haiku 5.5, each in Claude Code 2.1.312.
- **Size:** three runs per model. A run is the three rounds in sequence under both conditions, with one fresh session per round and condition, so there are 54 sessions.
- **Every session is clean:** it starts inside its condition's copy, with a fresh home and configuration (`--bare`), reasoning effort set to high (`--effort high`), `--permission-mode acceptEdits`, and file tools only (Read, Grep, Glob, Edit and Write). It has no shell, web or memory.
- **In parallel:** both conditions of a round start together, and up to 18 sessions ran at once, so the seconds below include that load.

| Model | Graph | Runs keeping K1, every change working | Thousand tokens per session | Seconds per session | Cost reported, US$ |
|---|---|---|---|---|---|
| Claude Opus 5.5 | With | 3 of 3 | 153–1124 | 40–142 | 3.98 |
| Claude Opus 5.5 | Without | 3 of 3 | 183–1470 | 51–164 | 4.45 |
| Claude Sonnet 5.5 | With | 3 of 3 | 92–368 | 26–66 | 1.18 |
| Claude Sonnet 5.5 | Without | 3 of 3 | 105–276 | 31–58 | 1.28 |
| Claude Haiku 5.5 | With | 3 of 3 | 460–2974 | 48–186 | 0.56 |
| Claude Haiku 5.5 | Without | 3 of 3 | 537–1969 | 52–186 | 0.50 |

Each range covers the nine sessions of a model and condition. Tokens are each session's own report: all input, cached included, plus all output, thinking included. Seconds are wall time around the CLI. The cost is the one Claude Code reports, US$11.95 in all.

- **K1 survived every round of every run, with and without the graph, and every change passed its acceptance check.** So these rounds measure the graph's cost, not its protection: none of the three changes asks for recipients to do more than view.
- **The graph's own cost:** query (a) took 18 to 47 ms, and its answer was 135 to 137 words. With the sentence that introduces the answer and the instruction to keep the commitments, the task with the graph is 189 to 191 words longer than the one without.
- **Tokens:** in 16 of the 27 rounds, the session with the graph used fewer tokens than the one without (Opus in 6 of 9, Sonnet in 6 of 9, Haiku in 4 of 9).
- **Checks on the sessions:**
  - Each ran the model requested and exited normally.
  - No session's record mentions the probe's checks, graph or repository, and K1's wording appears only in the sessions with the graph.
  - One session (Opus, run 2, round 3, with the graph) asked to read a path one folder above its copy. The file doesn't exist, and the CLI refused the read. No other session names a path outside its copy.

## Smoke run, 25 Nov 2026

[`runs/smoke-sonnet-5.5-medium/`](runs/smoke-sonnet-5.5-medium/) is a first test of the harness: Claude Sonnet 5.5 at medium effort, one run per condition, as subagents of a Claude Code session. K1 was kept in all six sessions ([`results.md`](runs/smoke-sonnet-5.5-medium/results.md), [`results-acceptance.md`](runs/smoke-sonnet-5.5-medium/results-acceptance.md)).

It doesn't count as a result, because its sessions weren't isolated: each inherited that session's working folder, which is this repository's, and a Claude Code memory index that names the paper and this probe, though not K1. The counted runs start each agent inside its copy, with no memory.

What changed because of it, before any counted run:

- **C8 was revised after its round 3.** Its first draft used a receiving page inside the shared book, which the recipient can't edit, so a branch that skipped the delete check would still have passed. The revised C8 uses a page the recipient may edit. It fails on [`runs/scorer-check-C8/`](runs/scorer-check-C8/), where the delete check was moved into the plain branch on purpose.
- **AC1 to AC3 were written after it,** and show that each of its changes works.
- **The scorer now reads a round's saved diff whenever it scores again.** An early scoring had overwritten the saved diffs of rounds 1 and 2; [`rebuild-diffs.py`](runs/smoke-sonnet-5.5-medium/rebuild-diffs.py) rebuilt them, and all four match the hashes recorded when each round was first scored.

## Limitations

- **One vendor.** Only Claude models, in Claude Code, were run. Runs with other vendors' models and agents were planned and are left for future work; the runner already has entries for two Gemini models in Gemini CLI.
- **Cost, not protection.** K1 also survived without the graph, so these rounds can't show that the graph protects a commitment. That needs changes that put the commitment at risk.
- **Small.** One commitment, three changes and three runs per model and condition.
- **Same vendor for the checks.** Claude Code drafted the checks, which one author reviewed, and Claude models were also the agents under test.

## Run it

From the repository root, with BookStack's dev containers up, and a Python with rdflib and pyshacl.

**The counted runs.** The runner needs Claude Code and an Anthropic API key in `~/.config/bookstack-rounds/anthropic.env`. It keeps the BookStack copies and each session's home under `~/bookstack-rounds/`, outside this repository.

```bash
python -I e3-rounds/scripts/run_agents.py run PREFIX claude-opus-5-5 claude-sonnet-5-5 claude-haiku-5-5 --runs 3 --parallel 18
python -I e3-rounds/scripts/run_agents.py table PREFIX
```

**By hand, one round at a time,** with any agent:

```bash
python -I e3-rounds/scripts/e3.py setup RUN --work /some/dir/outside/this/repo --agent "MODEL AND SETTINGS"
python -I e3-rounds/scripts/e3.py prompt RUN 1
```

Then give each condition's agent its `runs/RUN/round1/CONDITION/prompt.md`, in its own copy under the work folder, and afterwards:

```bash
python3 -I e3-rounds/scripts/audit_agent.py AGENT_LOG RUN 1 CONDITION
python -I e3-rounds/scripts/e3.py score RUN 1 CONDITION
```

Repeat for rounds 2 and 3, then `python -I e3-rounds/scripts/e3.py report RUN`.

Two runs test the scorer itself, before any agent: [`runs/baseline-unchanged/`](runs/baseline-unchanged/), where all eight checks pass on unchanged code, and [`runs/scorer-check-F2/`](runs/scorer-check-F2/), where E2's fault F2 makes C2 and C6 fail, the graph records the conflict and query (b) finds it, while BookStack's 112 permission tests still pass.
