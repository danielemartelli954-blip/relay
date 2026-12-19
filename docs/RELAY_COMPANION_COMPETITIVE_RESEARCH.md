# Relay Companion — competitive research

Collected 2026-12-18 with the search tool (standard mode, about 18 queries). **Method and limits.** Every row comes from search results (vendor pages, press, directories, repository READMEs). None of these products was installed or tested. Where sources disagree or only third parties reported something, it is marked. A "?" in the matrix means "not found in what I read", not "does not exist". Dates in several sources are inconsistent; status is as of this search only.

## 1. Status and what each product is

| Product | Status (as found) | What it is, in the sources' own terms |
|---|---|---|
| Claude Cowork (Anthropic) | Active; sources conflict on beta status and plans | Desktop app agent: local files, built-in browser (click, type, forms), parallel subtasks, plan approval before significant actions, admin permissions per team. Computer use needs the desktop app. |
| Claude computer use (Anthropic) | Not researched separately; per Cowork's help text it runs through the desktop app | — |
| OpenAI ChatGPT Work / agent | Active. ChatGPT Work announced 2026-07-09; desktop computer use "powered by GPT-5.6" | Agent across web, mobile and desktop using connected apps. |
| OpenAI Skydive | Active, newest. Reported 2026-12-14; macOS app, Pro users, outside EEA/UK | Real-time computer control claimed much faster than earlier computer use. Single source cluster (press); verify on OpenAI's page. |
| OpenAI Operator | Discontinued as a standalone product (folded into ChatGPT agent in 2025-07); I found no 2026 standalone availability | — |
| ChatGPT / Codex desktop pets | Active (Codex app setting "Pets") | Optional animated floating overlay showing whether Codex is running, waiting or done; custom pets via a "hatch-pet" skill. Per OpenAI docs and secondary articles. |
| Microsoft Copilot (Windows) | Vision: generally available. Copilot Actions: experimental, Windows Insiders from 2025-11; I found no 2026 GA news. "Hey Copilot": opt-in, off by default | Voice wake word, screen sharing to the assistant (cloud), sandboxed "Agent Workspace" for file tasks, limited folder access by default (one report says Documents, Downloads, Desktop, Pictures). |
| Kimi Work (Moonshot) | Beta since 2026-06-03 (help center); Windows listed as supported there, "coming soon" on another page | Local desktop agent: authorized folders, files, browser capture, scheduler, "approval before execution" mode, up to 300 sub-agents. Free download, paid core features. Kimi "OK Computer" (2025-09) is the earlier mode. |
| Rabbit r1 / LAM playground / DLAM | Active but reviewers call it unfinished (2026 reviews). DLAM (2026-01): lets r1 control Windows/Mac by natural language | Hardware device plus web-agent playground. |
| Rewind / Limitless | **Discontinued/acquired**: Meta acquired Limitless 2025-12-05; Rewind Mac app capture disabled around 2025-12-19; pendant sales stopped (press and a competitor's blog; no official page read) | Was a screen/audio memory. |
| Raycast AI | Active (changelog v2.14, 2026-11). Windows version exists | AI chat with extensions, agents with workspaces and memory, scheduled agents, MCP server, browser control (v2.14), your own Claude/ChatGPT account or local Ollama. |
| Open Interpreter | Active; Rust rewrite reported (0.0.26 on 2026-07-16 per one source; another lists 0.0.17 on 2026-06-20 — conflict); license reported as Apache 2.0 | Terminal agent plus "Interpreter Desktop" for cross-app work. |
| browser-use | Active, MIT, open source (about 121k stars, unclear date) | Library for browser agents plus cloud browser/agent API. |
| DesktopCtl | Active, small; macOS Apple Silicon first | Local CLI + daemon that lets any AI see and control the desktop; says no screenshots leave the machine; visual indicator while the agent acts. Vendor claims only. |
| BEBO | Small open-source hobby project (one developer post): Windows pet, Groq API, Llama 3.3 | Desktop pet with AI actions. |
| "Agent Pet Companion" | Not found under that exact name. Closest real ones: **AgentPet** (macOS menu bar; Claude Code, Codex, Gemini CLI states), **Hopet** (macOS pet via CLI hooks), **Agent Paperclip** (desktop companion: done / needs input / context used), **OpenPets** (plugin pet platform for Claude Code, Codex, Cursor) | Early, mostly macOS, few stars. |
| "Pet Assistant" | Not identified (not a product I could find) | — |
| Enconvo | Active per directory listings (unverified, no official page read) | Mac AI launcher, 150+ tools, MCP support, computer/browser use, per-action permissions in a recent version (unconfirmed). |
| APOLO | Not found as a desktop product. Only a chatbot persona on Shapes (2025) | — |
| Cross-agent memory/handoff tools | Active, many small projects (ECC memory vault, Memorix, MemPalace, plain handoff files); Relay's own earlier survey lists more | Local shared memory across Claude Code, Codex, Cursor, mostly via MCP, hooks or files. |

## 2. Matrix

`Y` = stated by sources, `p` = partial or limited, `n` = sources imply no, `?` = not found. Windows column = a Windows build is stated.

| | Mascot | Voice | Computer/ browser use | File control | Agent integration | Own memory | Proactive/ scheduled | Permission model | Local/ privacy | Windows |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Cowork | n | ? | Y | Y | Y (MCP, plugins) | p | ? | Y (plan approval, admin) | cloud models | Y |
| OpenAI ChatGPT Work/Skydive | n (Codex has pets) | Y | Y | Y | Y | Y | p | p | cloud | p (Skydive: Mac) |
| Codex pets | Y (status only) | n | n | n | Codex only | n | n | n | with Codex | ? |
| Microsoft Copilot | n | Y ("Hey Copilot") | Y (Actions, Vision) | Y (limited folders) | p | Y | ? | Y (off by default, workspace) | cloud for Vision/voice | Y |
| Kimi Work | n | ? | Y (browser) | Y | p | ? | Y (scheduler) | Y (approval mode) | local run, cloud model | Y (disputed) |
| Rabbit | device | Y | Y (web) | n | n | ? | ? | ? | cloud | via DLAM |
| Raycast AI | n | ? | Y (browser) | p | Y (MCP) | Y (agent memory) | Y (scheduled agents) | p | local option (Ollama) | Y |
| Open Interpreter | n | ? | Y | Y | p | ? | ? | p | can be local | Y |
| browser-use | n | n | Y | n | library | n | n | n | self-host | Y |
| DesktopCtl | n | n | Y | p | Y (any agent) | n | n | p (OS permissions) | local | n (macOS) |
| Enconvo | n | ? | Y | Y | Y (MCP) | ? | ? | p | ? | n (Mac) |
| AgentPet / Hopet / Paperclip / OpenPets | **Y (2D pets)** | n | n | n | **Y (hooks: Claude Code, Codex, others)** | n | n | n | local | mostly n |
| Cross-agent memory tools | n | n | n | n | **Y** | **Y** | n | n | local | Y |
| **Relay Companion today** | **Y (3D, rigged)** | n | n | n | p (Claude Code hooks, events) | Y (Relay memory) | n | n | local, no network | Y |

Cost and latency are not in the matrix: sources did not give comparable numbers and I will not invent any.

## 3. What this shows

1. **A mascot that shows coding-agent status is not new.** OpenAI ships one inside Codex; at least four open-source projects do it for Claude Code and Codex. Relay's 3D rig is a quality difference, not a category difference.
2. **Computer, browser and file control is crowded** by Anthropic, OpenAI, Microsoft, Moonshot, Raycast and open-source projects, all with larger model access. Competing there on capability is a losing position.
3. **Cross-agent memory and handoff exist** as many small tools. Relay's earlier gap analysis already said so.
4. **Proactivity today means schedules** (Raycast, Kimi). Context-triggered, attention-budgeted initiative was not found in the sources I read; absence of evidence only.
5. Two prominent memory-recording products were discontinued or acquired (Rewind/Limitless). Continuous screen/audio capture is a business and trust risk, which supports the spec's "no continuous screenshots".

## 4. Sources

- https://claude.com/product/cowork and https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork
- https://openai.com/index/meet-skydive/ ; https://www.macrumors.com/2026/07/09/openai-chatgpt-work/ ; https://techcrunch.com/2025/07/17/openai-launches-a-general-purpose-agent-in-chatgpt
- https://developers.openai.com/codex/app/settings ; https://developers.openai.com/pt-BR/docs/pets ; https://www.fonearena.com/blog/481584/openai-codex-pets-real-time-task-overlay.html
- https://blogs.windows.com/windows-insider/2025/11/17/copilot-on-windows-copilot-actions-begins-rolling-out-to-windows-insiders/ ; https://blogs.windows.com/windowsexperience/2025/10/16/making-every-windows-11-pc-an-ai-pc/
- https://www.kimi.com/help/kimi-work/overview ; https://decrypt.co/370954/moonshot-ai-kimi-work-300-agents-desktop
- https://www.rabbit.tech/blog/first-major-update-of-2026-dlam-openclaw-and-a-surprise ; https://www.rabbit.tech/lam-playground ; https://androidauthority.com/rabbit-lam-playground-3486938
- https://9to5mac.com/2025/12/05/rewind-limitless-meta-acquisition/ ; https://techcrunch.com/2025/12/05/meta-acquires-ai-device-startup-limitless/
- https://www.raycast.com/changelog ; https://raycast.com/ai ; https://9to5mac.com/2026/12/07/raycast-can-now-automate-tasks-across-websites-and-your-mac/
- https://realpython.com/python-interpreter/ ; https://ai-tldr.dev/releases/openinterpreter-rust-0-0-26/index.md
- https://github.com/Browser-Use/browser-use
- https://raw.githubusercontent.com/yaroshevych/desktopctl/main/README.md
- https://dev.to/bhavik_thakkar_63c824f01b/i-built-a-free-ai-desktop-pet-for-windows-powered-by-llama-33-70b-2j8i (BEBO)
- https://github.com/ntd4996/agentpet ; https://github.com/fredruss/agent-paperclip ; https://github.com/BinaryFroggy/Hopet ; https://github.com/alvinunreal/openpets
- https://alternativeto.net/software/enconvo/about
- https://www.augmentcode.com/learn/ecc-2-1-cross-harness-memory-vault ; https://github.com/AVIDS2/memorix
- Internal: `docs/RELAY_COMPETITIVE_GAP_ANALYSIS.md` (2026-12-15)

## 5. Not done

No hands-on test of any product. Pricing, latency, privacy policies and the full permission models were not read from primary pages. Before any public claim about a competitor, check its official page.
