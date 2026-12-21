# Work Exchange

**Relay connects the AI tools you already use, so your work can move between them without losing context.**

A spec written in ChatGPT, a task for Claude Code, a review from Codex: each becomes a **work package** that
carries the goal, the acceptance criteria, the constraints, the relevant files and the permissions. The tool that
does the work sends back a **result package**. Relay adds which files really changed, and a person decides whether
it is done.

Relay does not run the models, does not hold any provider's login, and does not call an AI to decide anything.
Moving work between tools is deterministic and local.

## The path of a work package

```
 capture                       inbox                          work
 ───────                       ─────                          ────
 relay work create  ─┐
 relay work paste    │                                 relay work open <id>   (routes; approves if you run it)
 browser extension   ├──► incoming ──approve──► ready ───────────────────────► the tool reads the brief:
 MCP create tool     │    (a person)              │                            relay work show <id> --for-agent
 relay work import  ─┘                            │                            or relay_get_work_package
                                                  ▼
                                             in_progress ◄── relay work start / relay_start_work_package
                                                  │          (Relay records a baseline of the project's files)
                                                  │
                                                  ├── result: relay work result / relay_submit_result
                                                  ▼   (Relay adds the files that really changed)
                                            review_needed ── optional: relay work review <id> --to chatgpt|codex
                                                  │                    relay work feedback <id> "<review>"
                                 accept ◄─────────┴─────────► rework (corrections from you or from the review)
                                completed                     ready again: same package, next round
```

States: `incoming`, `ready`, `in_progress`, `blocked`, `review_needed`, `completed`, `failed`; `archived` is a flag.
The allowed moves are `relay.work.schema.TRANSITIONS`. An agent's result never completes a package: `completed`,
`partial` and `needs_review` all lead to `review_needed`, and only a person runs `accept`.

## Components

| Part | File | What it does |
|---|---|---|
| Schema | `src/relay/work/schema.py` | Work Package and Result Package models, versioning, migration, transitions, secret masking, safe paths. JSON Schemas in `docs/protocol/`. See [WORK_PACKAGE_SCHEMA.md](WORK_PACKAGE_SCHEMA.md), [RESULT_PACKAGE_SCHEMA.md](RESULT_PACKAGE_SCHEMA.md). |
| Store | `src/relay/work/store.py` | Files under `<Relay home>/work/`, one lock, revision checks, per-package history, global event log, duplicates, baseline and observed changes, export and import, deterministic structuring of a pasted spec. |
| Brief | `src/relay/work/brief.py` | The markdown an agent reads: goal, criteria, permissions, corrections; imported text fenced as data. Review requests for chat tools. |
| Context | `src/relay/work/context.py` | Adds the project's own decisions, failed attempts, facts and open tasks that match the package, in about 2,400 characters, from trusted Relay memory only. |
| Providers | `src/relay/work/providers.py` | What each tool supports and how it is really connected here; deterministic routing. See [PROVIDER_ADAPTERS.md](PROVIDER_ADAPTERS.md). |
| MCP server | `src/relay/work/mcp.py` | `relay mcp`: a local stdio server with 10 tools. See [../integrations/MCP.md](../integrations/MCP.md). |
| Browser bridge | `src/relay/work/bridge.py` | Native messaging host `dev.relay.work` for the extension. See [../integrations/BROWSER_EXTENSION.md](../integrations/BROWSER_EXTENSION.md). |
| CLI | `src/relay/work/cli.py` | `relay work ...` (`--json` where scripts need it) and `relay mcp`. See [../CLI_REFERENCE.md](../CLI_REFERENCE.md#relay-work). |
| Dashboard | `src/relay/dashboard/` | The **Work between tools** page: the inbox by state; Approve, Accept, Rework, Archive. |
| Extension | `extension/` | Chrome/Edge MV3 "Send to Relay": selection, preview, send; attach a review. |

Security: [SECURITY.md](SECURITY.md).

## Storage

```
<Relay home>/work/            (RELAY_HOME, or ~/.relay-home)
  packages/<uuid>/
    package.json              the work package (its revision is checked on every save)
    brief.md                  what an agent reads, written again on every change
    history.jsonl             this package's events
    baseline.json             file hashes taken at start, for observed changes
    results/<result_id>.json  one file per result; the same result_id is stored once
  events.jsonl                global event log, numbered (seq)
  bridge.json                 paired extension ids (no secrets)
  .lock                       one writer at a time; a lock older than 30 s is taken over
```

Work packages live outside any project, because they move between tools and sometimes between projects. A
package names its project folder; Relay checks before using it that the folder exists and, for project context,
that it has trusted Relay memory. An imported package never keeps the sender's path.

## Events

`events.jsonl` holds JSON lines with `seq`, `at`, `type`, `package_id`, `actor`, `data`; `relay work events --since
<seq>` reads them. Types: `work_package.created`, `.updated`, `.routed`, `.started`, `.blocked`, `.review_received`,
`.note_added`, `.reopened`, `.completed`, `.failed`, `.archived`, `.exported`, `.imported`;
`result_package.received`; `approval.requested`, `approval.granted`; `mcp.tool_called` (tool, package, success;
never the arguments).

## Routing (no AI)

`relay work suggest <id>` ranks providers from the package's preferred provider, its task type (development and
review favour coding agents; research and questions favour chat tools) and what is installed and connected here.
Tools that are not available rank last and say why. `relay work open` proposes; the person decides.

## Companion

Work Exchange gives the Companion `relay work summary` (JSON: counts per state, what is being worked on and by
which tool, how many packages need a person, the latest event number). The snapshot change that would show it is
proposed, not applied: [../integrations/COMPANION.md](../integrations/COMPANION.md). The mascot is unchanged.

## Research behind the design (checked 2026-12-18)

- **MCP** is the one standard all the coding agents here can call (Claude Code, Codex, Gemini CLI, Cursor,
  Windsurf). The latest specification is 2026-07-28; Relay's server answers it and the four before it.
  Sources: modelcontextprotocol.io/specification/2026-07-28, blog.modelcontextprotocol.io/posts/2026-07-28.
- **ChatGPT** can use custom MCP connectors in developer mode. OpenAI's help page lists Business, Enterprise and
  Edu; availability on personal plans is not confirmed, and a connector needs a server reachable over HTTPS,
  which Relay will not expose. So ChatGPT is reached through the browser extension or the clipboard.
  Source: help.openai.com/en/articles/12584461.
- **Codex** has an App Server (JSON-RPC over stdio) and an SDK for automation. To exchange work, its MCP client
  is enough and needs no Codex-specific code in Relay. Sources: developers.openai.com/codex/app-server,
  openai.com/index/unlocking-the-codex-harness.
- **Gemini CLI** reads MCP servers from `~/.gemini/settings.json` (`gemini mcp add`).
  Source: geminicli.com/docs/tools/mcp-server.
- **A2A** (v1.0; now at the Agentic AI Foundation) is for agents that run as network services. The tools here are
  local programs and chat sites: [../integrations/A2A.md](../integrations/A2A.md).
- **Related products** either run the agents themselves (orchestrators, multi-agent frameworks) or store context
  for one tool (memory MCP servers, rules files). Relay keeps the person in charge of moving work, uses each tool
  as it already is, and checks results against the files.
