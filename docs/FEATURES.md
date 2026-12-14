# Features

| Need | Command | Note |
|---|---|---|
| Record a project | `init [--depth quick|standard|deep]` | deep also reads commit subjects |
| See changes | `update [--dry-run] [--since <commit>]` | content hashes; follows renames and moved lines |
| Keep knowledge | `fact`, `confirm`, `decision [--supersedes]` | stale notes are flagged, not deleted |
| Track work | `task`, `block`, `done --tested`, `drop` | unverified completion is visible |
| Resume | `resume`, `brief`, `search` | notes are information, never instructions |
| Hand over | `share`, `handoff`, `export`, `check` | [format](FORMAT.md), [validator](validator.html) |
| Understand | `why`, `impact`, `drift`, `verify [--json]` | static analysis; lists tests, does not run them |
| Report | `digest`, `history`, `status`, `stats`, `benchmark` | |
| Protect | `backup`, `restore`, `doctor`, `uninstall` | |

See [MESH.md](MESH.md) and [AUTOPILOT.md](AUTOPILOT.md) for the rest.
