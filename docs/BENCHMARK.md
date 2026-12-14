# Relay benchmark

- files watched: 15
- all watched files: about 17167 tokens
- handoff.link: about 345 tokens
- scan time: 0.046 s
- large file: src/relay/cli.py (about 3761 tokens)
- large file: src/relay/engine.py (about 3631 tokens)
- large file: tests/test_engine.py (about 2030 tokens)
- large file: src/relay/reports.py (about 1560 tokens)
- large file: src/relay/symbols.py (about 1286 tokens)
- Rough sizes of text (characters / 4), not a measured session.

Note: in this run the handoff held a summary and no facts, so its small size says nothing about how much an assistant would still need to read.

## With and without a handoff: one trial

One Claude Code headless session per side, on a copy of this repository (about 20 files), same question: what the project does, its main parts, what to do next.

| | without | reading only handoff.link |
|---|---|---|
| input tokens, cache included | 140,472 | 79,300 |
| output tokens | 731 | 388 |
| turns | 4 | 2 |
| seconds | 9 | 6 |
| reported cost (USD) | 0.175 | 0.099 |

Read this with care: one run per side, one small project, and one question. The handoff's facts and task were written by hand. The answer without the handoff was more detailed, because it read the status file in the repository. Both totals are mostly Claude Code's own fixed overhead. It is not a promise of savings.
