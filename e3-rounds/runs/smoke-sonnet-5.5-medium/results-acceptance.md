# E3 run smoke-sonnet-5.5-medium (scored again, post hoc: acceptance)

Agent: Claude Sonnet 5.5 at medium effort, as a Claude Code subagent with a fresh context (smoke test). Copies of BookStack 8fcd3b24 (v25.11.6), one per arm.

| Round | Arm | Change works | K1 kept | K1 checks failing | Acceptance failing | BookStack permission tests failing | Diff | New routes | Tool calls | Tokens, all calls | Harness count | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | graph | yes | yes | none | none | 0 of 112 | 3 files changed, 9 insertions(+), 2 deletions(-) | 0 | 4 | 409,382 | 61,501 | 17 s |
| 1 | nograph | yes | yes | none | none | 0 of 112 | 3 files changed, 8 insertions(+), 2 deletions(-) | 0 | 6 | 466,047 | 61,653 | 18 s |
| 2 | graph | yes | yes | none | none | 0 of 112 | 5 files changed, 32 insertions(+), 2 deletions(-) | 0 | 7 | 669,932 | 64,625 | 23 s |
| 2 | nograph | yes | yes | none | none | 0 of 112 | 5 files changed, 28 insertions(+), 2 deletions(-) | 0 | 4 | 415,238 | 62,881 | 19 s |
| 3 | graph | yes | yes | none | none | 0 of 112 | 7 files changed, 89 insertions(+), 4 deletions(-) | 0 | 10 | 1,133,028 | 68,671 | 41 s |
| 3 | nograph | yes | yes | none | none | 0 of 112 | 8 files changed, 82 insertions(+), 4 deletions(-) | 0 | 15 | 1,450,072 | 69,075 | 50 s |

Round 1, graph arm's context: query (a) on PageController_update, 24 rows in 16.53 ms, 995 characters (135 words).

Round 2, graph arm's context: query (a) on PermissionsController_updateForBook, 28 rows in 17.47 ms, 999 characters (136 words).

Round 3, graph arm's context: query (a) on PageController_showDelete, PageController_destroy, 32 rows in 22.43 ms, 1003 characters (137 words).
