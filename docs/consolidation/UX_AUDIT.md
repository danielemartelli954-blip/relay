# UX audit (consolidation)

The 0.5/0.6 UX work is in [../USER_EXPERIENCE_AUDIT.md](../USER_EXPERIENCE_AUDIT.md) and [../product-audit/](../product-audit/).
This page covers the integrated product.

## Journeys checked

| Journey | What was done | Finding |
|---|---|---|
| A, tutor | `tutor ask` with no provider | Clear refusal plus what stays local. No fake answer |
| B, learning | lesson → wrong answer → hint → right answer → resume | Resume by "continuiamo con python" ran the project resume: **fixed** |
| C, Work Exchange | capture → preview → approve → Claude Code → result → review | Works. The result view keeps claims, observations and tests apart and says what to do next (`accept`, `review`, `rework`) |
| D, project | `init`, `resume`, dashboard | Unchanged from 0.6.0; pages render |
| E, companion | dashboard page, snapshot, CLI | Desktop window not run (not built here) |
| F, providers | MCP tools, `relay work providers` (suite) | The two provider lists (`relay work providers` and `relay companion tutor providers`) can confuse: see known issues |

## Defects

| Defect | Severity | State |
|---|---|---|
| Tutor packages invisible in the inbox and the dashboard | P1 | Fixed (one Work Exchange) |
| "Choose between X and Y" not routed to Think-with-me | P2 | Fixed |
| Lesson resume hijacked by project resume | P2 | Fixed |
| Tutor and companion texts are Italian only; the product's main language is English (README in 4 languages) | P2 | **Open.** This needs a translation layer for the companion strings, which is outside a consolidation |
| Two "providers" commands with different meanings | P3 | Open; documented in ARCHITECTURE_AUDIT.md |

Design system: no new styles were added. The two new dashboard pages reuse the existing `head`, `rows`, `chip`, `button` and `empty` components.
