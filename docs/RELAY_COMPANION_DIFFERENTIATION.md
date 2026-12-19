# Relay Companion — originality gate and differentiation

Date: 2026-12-18. Based on `RELAY_COMPANION_DISCOVERY.md` and `RELAY_COMPANION_COMPETITIVE_RESEARCH.md`. Rule applied: no "first" or "only" without proof. The research was about 18 search queries with no hands-on tests, so it can show that something exists, never that it does not.

## 1. Gate questions

**What already exists (individually).**
- An animated desktop mascot showing coding-agent state (Codex pets; AgentPet, Hopet, Agent Paperclip, OpenPets).
- Computer, browser and file agents with approval modes (Cowork, ChatGPT Work/Skydive, Kimi Work, Copilot Actions, Raycast, Open Interpreter, Enconvo).
- Local shared memory and handoff across coding agents (ECC memory vault, Memorix, many small tools; Relay's own survey).
- Scheduled agents (Raycast, Kimi). Voice assistants on the desktop (Copilot).

**What combinations exist.** I found Raycast (agents + memory + schedules + MCP + browser, not embodied, not cross-agent-session-aware) and Kimi Work (local agent + scheduler + approval, not embodied). I found no product combining an embodied interface with cross-agent session awareness and permission-gated actions. That is an absence in a limited search, not a proof.

**Open problems visible in the sources.**
- Reliability and speed of computer control (Rabbit reviews; Skydive's pitch is speed).
- Cross-tool context is stitched by hand (forum threads, handoff files).
- Trust: Copilot's cloud screen sharing; the Rewind/Limitless shutdown shows continuous capture can disappear with the company.
- Interruptions: no source describes a measured attention budget for proactive help.

**Relay's distinctive traits (true today).**
1. Local, deterministic, no network, no AI calls in Relay itself.
2. Memory with provenance: facts tied to content hashes, stale flagged, never deleted.
3. Coordination with evidence: claims, conflicts, honest "stale/unknown" statuses.
4. A 3D rigged mascot already reacting to real events at ~0.6% of the CPU on 16 threads (one measurement).

**Easy to copy.** The mascot, the status states, a handoff file, an approval prompt. Anyone with an agent hook can do these in days. Do not build the story on them.

**Possible structural difference (hypotheses to validate, not claims).**
- *Evidence-backed continuity*: the companion's suggestions cite Relay evidence (which session, which claim, which changed file) instead of model guesses. Hard to copy without first building the memory and coordination layer.
- *Zero-cost idle and deterministic-first*: rules decide; an LLM is called only for text the person asked for. Makes initiative cheap enough to be always on. Competitors are model-first.
- *Attention budget with a mute that really mutes*: measurable (interruptions per hour, dismissal rate) — but only if tested with people; no result exists yet.

## 2. Honest position

The spec's phrase "continuity-aware personal assistance" bundles eight ideas. Against the research:

| Idea | Verdict |
|---|---|
| Personal intent | Relay has no personal intent today (see Discovery §1). Weakest link. |
| Project continuity | Real, Relay's strength; not unique alone. |
| Cross-agent awareness | Real but being built by many; Relay's evidence angle is the differentiator. |
| Contextual initiative | Unproven anywhere in my sources; the most original and the riskiest (annoyance). |
| Permission-aware actions | Table stakes now (Cowork, Kimi, Copilot all have approval). Needed, not distinctive. |
| Local-first memory | Exists elsewhere; Relay's provenance angle is the differentiator. |
| Low-token operation | A genuine design edge if measured; claim only with numbers. |
| Embodied interface | Exists as 2D status pets and OpenAI's own; 3D quality is not a moat. |

**Recommendation.** Do not compete on action breadth with Anthropic, OpenAI, Microsoft and Moonshot. Spend the effort where Relay has something others lack: the development assistant (Stage 3), contextual initiative with an attention budget (Stage 5), and the permission/audit core (Stage 2, 4) kept small. Treat "desktop productivity" (Stage 7) as a thin optional adapter layer (open file/folder, clipboard, project notes), not a general computer agent. State this narrowing to the owner before Stage 1, since it changes the spec's scope.

## 3. Claims policy for this project

- Never write "first", "only", "unique" in any user-facing text unless a source and a date back it.
- Competitor statements in docs cite the research file and carry its date.
- Any performance or token claim needs a measured number and the machine it came from (as in `COMPANION_INSTALLATION.md`).
- Usability: the 5–8 person protocol will be written in Stage 9. No participants are contacted and no results are invented; until then, every user-experience claim is "hypothesis".

## 4. What would invalidate this document

A competitor shipping cross-agent, evidence-backed initiative in an embodied desktop assistant; Relay's evidence angle not helping in real tests (suggestions with evidence ignored as often as without); or the owner deciding the companion must act broadly, which moves it into the crowded part of the matrix.
