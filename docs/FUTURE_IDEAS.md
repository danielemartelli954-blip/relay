# Future ideas

Ideas noticed while simplifying and testing Relay. None is implemented, and none is promised. Each says what problem it
would solve, why Relay cannot already solve it, and a rough cost to build and to keep working.

| Idea | User problem | Why Relay cannot do it today | Build cost | Maintenance cost |
|---|---|---|---|---|
| Lighter hook path inside a project | Each Claude Code hook takes about 0.7 s inside a project (measured on the test machine) | Every hook loads the whole CLI; importing it alone takes about 0.45 s. Outside projects the hook already returns in about 0.17 s | Medium: a small hook module importing only what each event needs | Low, but every new hook feature must respect the lean path |
| Faster update at session end | Claude Code gives all `SessionEnd` hooks 1.5 s together, so on a large project the final update can be cut short | The update rehashes every watched file; the next start or `relay update` catches up, but late | Medium | Medium: two update paths to keep equivalent |
| Save from the dashboard | Saving a checkpoint needs the terminal, while tasks and facts can be added in the dashboard | The dashboard has no checkpoint action | Small | Low |
| Last-signal age on the Sessions page | A session that never sent an end looks alive until it turns stale | The page shows the status word, not how long ago the last signal came | Small | Low |
| Too-large files in the dashboard update message | The CLI names files that grew too large to watch; the dashboard message does not | The dashboard summary counts only changed, added and deleted files | Small | Low |
| Install the plugin straight from GitHub | Today the Claude Code plugin needs a local copy of the repository | `/plugin marketplace add danielemartelli954-blip/relay` has never been tried | Small: one real try, then docs | Low |
| Codex validation | The Codex skill has never run inside Codex | Codex is not installed on the test machine | Needs a machine with Codex | Low |
| Drift that knows imported names | `relay drift` cannot tell a removed function from a library function the project does not use; it lists those as "not proven wrong" | Drift compares names with the project's own code only | Medium: reuse the import index built for `impact` | Medium: per-language import rules |
| Fewer overlapping commands | `brief`, `context`, `resume` and `digest` answer close questions | Help is now grouped, but each still exists, and removing one would break scripts and habits | Medium: a deprecation plan with warnings over releases | Lower afterwards |

Related: [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md), [USER_EXPERIENCE_AUDIT.md](USER_EXPERIENCE_AUDIT.md).
