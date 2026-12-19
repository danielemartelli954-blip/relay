# Relay Companion — performance and cost

One machine: Windows 11, Ryzen 7 5700X3D (16 threads), Radeon RX 580. 2026-12-18. Each figure is from the runs named; none is a benchmark across machines.

| What | Result | How measured |
|---|---|---|
| AI calls, tokens | **0** | There is no AI in the package. Test `test_idle_and_decisions_make_no_ai_calls` asserts the provider counters stay at 0 across `build`, `decide` and `check`. No network module is imported by the new files. |
| Resident cost of the core when idle | none | The core is commands, not a service. Between commands no process of it runs. |
| One `relay companion suggest` from the shell | about 1.0 s (5 runs, mean 1.02 s) | Wall time including Python start-up and the Relay import; the decision itself is not the cost. |
| One `relay companion snapshot --json` | about 1.1 s (5 runs, mean 1.13 s) | Same; unchanged by this work apart from reading three small files. |
| `decide()` (initiative rules) | about 3 µs per call | 10 000 calls in-process. |
| Active window title | about 14 ms per call | one call; only when enabled. |
| Automated tests | 59 core tests in 2–7 s; full suite 173 passed, 3 skipped in 76 s | pytest, 2026-12-18. |
| Mascot idle, hidden, reacting, start-up | 9.9% of one core (0.6% of 16 threads) and 238 MB idle; 7.1% / 281 MB reacting; 2.4% / 278 MB hidden; ready in 1.1–1.4 s | Earlier measurement, [COMPANION_INSTALLATION.md](COMPANION_INSTALLATION.md). **Not re-measured** after the companion field and six panel buttons were added; expect no visible change, unverified. |

## Honest notes

- A shell call costs about a second. Initiative runs when the person asks (button, command), and the mascot app also calls it at most once every 5 minutes, only for people whose snapshot carries the `companion` field (they have used the core). Do not poll it every few seconds.
- The audit log appends one line per step and re-reads the last line each time; it is meant for tens of thousands of lines, not millions. Not tested at that size.
- Frame rate of the mascot was never measured.
