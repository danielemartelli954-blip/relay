# Instant Access: differentiation

Relay is not unique in the world and this document does not say so. Section 1 lists what others already do. Section 2 is a proposal for what Relay can be recognised for; it is a hypothesis until people use it.

## 1. Already on the market (do not claim)

- A global hotkey that opens a text box (Raycast, ChatGPT desktop, Windows Copilot and others).
- Sending selected text, a screen area or the screen to an AI (Raycast Screen Awareness; ChatGPT Work with Apps).
- A mascot that shows coding-agent status (Codex pets, AgentPet, Hopet, Agent Paperclip, OpenPets).
- Computer, browser and file control by an agent (Cowork, ChatGPT Work, Kimi Work, Open Interpreter and others).
- Shared memory across coding agents (many small tools).

## 2. The proposed combination

No single item below is new. The claim is the *combination in one local, small tool*:

1. **The project's recorded state is the context.** "Where was I?" is answered from `.relay/` (facts with their source file, tasks, decisions, handoffs), not from a model and not by asking you again. This works with no AI at all.
2. **Cheapest road first, visibly.** Rules answer what they can (0 tokens). A model is used only when you turned a provider on, and the panel says which road a request took (`CONTEXT_REQUEST · local · done · 585 ms`).
3. **Context with honesty.** Each context item is labelled verified, inferred or unavailable, and the AI receives a few lines, not the project (13 estimated tokens for the sample project in the benchmark).
4. **The AI is advice-only.** No tools, no file access, a neutral folder. Selected or clipboard text is data and makes the request wait for your approval before anything leaves the machine.
5. **Verifiable actions.** Every action is verified before it is called done and written to a hash-chained local audit; Stop kills the child process.
6. **Attention budget.** Proactive suggestions come from deterministic rules with quiet hours, back-off and a per-hour cap, not from a model.

## 3. What would disprove it

- If people do not use "where was I" because their agent already remembers, the memory-first premise fails.
- If a 3 ms window is not the bottleneck and the 0.6 s context load is, the speed claim is hollow until a Rust-side cache exists.
- If users turn the AI provider on and never use the local roads, Relay is a thin client of someone else's model.
- If competitors ship project-state memory inside their launchers, the combination narrows to the permission and audit model.

## 4. Not claimed

No screen understanding, no voice, no multi-app control, no calendar or email, no comparison of answer quality with any competitor. None was measured.
