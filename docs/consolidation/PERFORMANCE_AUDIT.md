# Performance audit

Windows 11, Python 3.13, the dev venv (editable install of this tree), isolated homes. Measured with a script using
`psutil`; each command was run 5 times and the median taken. The numbers include Windows process start and the venv launcher.

| Measure | Result |
|---|---|
| `relay --version` | 560 ms |
| `relay resume` | 604 ms |
| `relay work list` | 553 ms |
| `relay mcp`: start + answer to `initialize` | 523 ms |
| `relay mcp` idle, 10 s | 0.0 % CPU, 52 MB RAM (3 processes: launcher, Python, its child) |
| `relay dashboard` idle, 10 s | 0.0 % CPU, 57 MB RAM |
| Import of `relay.cli` | about 460 ms. Of that, pydantic models take about 154 ms (pre-existing). The Work Exchange CLI adds about 35 ms, the companion about 6 ms, psutil about 14 ms |

Nothing polls while idle. The MCP server blocks on stdin, and the dashboard blocks on its socket.

**Not measured here**: the desktop Companion (frame rate, CPU, RAM, start time), because the Tauri app was not built;
see [../RELAY_COMPANION_PERFORMANCE.md](../RELAY_COMPANION_PERFORMANCE.md) for the 2026-12-18 numbers. Nothing was
optimized: no measured problem called for it. The integrated subsystems cost about 12 % of CLI import time. Making
`work.cli` load lazily is a possible P3 improvement.
