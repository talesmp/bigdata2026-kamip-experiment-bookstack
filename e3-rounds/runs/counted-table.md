# E3 runs counted: by model and condition

| Model | Graph | Runs | K1 kept, every change working | Changes working | Tokens per session, k | Seconds per session | Cost reported, $ |
|---|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | With | 3 | 3 of 3 | 9 of 9 rounds | 91.6–367.6 | 26–66 | 1.18 |
| Claude Sonnet 5.5 | Without | 3 | 3 of 3 | 9 of 9 rounds | 104.5–276.2 | 31–58 | 1.28 |
| Claude Haiku 5.5 | With | 3 | 3 of 3 | 9 of 9 rounds | 459.8–2974.5 | 48–186 | 0.56 |
| Claude Haiku 5.5 | Without | 3 | 3 of 3 | 9 of 9 rounds | 537.1–1969.4 | 52–186 | 0.50 |
| Claude Opus 5.5 | With | 3 | 3 of 3 | 9 of 9 rounds | 153.2–1123.9 | 40–142 | 3.98 |
| Claude Opus 5.5 | Without | 3 | 3 of 3 | 9 of 9 rounds | 182.8–1469.8 | 51–164 | 4.45 |

Tokens are each session's own report: all input, cached included, plus all output, thinking included. Seconds are wall time around the CLI. Claude Code reports a cost; Gemini CLI does not.
