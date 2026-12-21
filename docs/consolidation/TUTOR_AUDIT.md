# Tutor audit

The tutor is **rule-based**: no language model chooses a mode or a provider. It answers by itself only where Relay has
real local knowledge. Everything else goes to a provider that the person declared, after a preview and with their approval.
The design is in [../RELAY_COMPANION_TUTOR.md](../RELAY_COMPANION_TUTOR.md).

## What was run (CLI `relay companion tutor ask`, isolated settings, no provider configured)

| Mode | Request | What happened | Verdict |
|---|---|---|---|
| Teacher | "voglio imparare python da zero" | Lesson 1/5 with explanation, example and question. Wrong answer "5" got a hint; right answer "6" moved on to lesson 2 | Works for the one built-in course (Python basics) |
| Teacher, resume | "continuiamo con python" | **Bug found**: it ran `relay.resume` (the project's resume) instead of continuing the lesson | **Fixed**: a continue phrase that names a course already started resumes the lesson, keeping the person's goal and level. Re-run by hand after the fix; regression test added |
| Teacher, other topic | "insegnami git" | "Non posso rispondere a questo da solo…", then the local capabilities that remain. The goal is noted in learning memory | Honest: no course, no provider, no invented answer |
| Explainer | `ModuleNotFoundError: No module named 'requests'` | Local explanation plus a way to verify it; "nessun dato è uscito dal computer" | Works for the errors it knows |
| Guide | "guidami a pubblicare il sito" | No provider, so it says so and lists what is local | Honest; guided paths need a provider |
| Think with me | "aiutami a decidere tra sqlite e postgres" | **Bug found**: classified `general`, not `think` | **Fixed**: choosing between options ("decidere tra", "meglio X o Y", "confronta", "should I") is Think-with-me. Test added |
| Build with me | "voglio costruire un programma hello" | Four questions to make the requirements checkable, then package `e79409fe` created in the Work Exchange (`relay work show e79409fe`), and "no provider can run it now". Nothing sent | Now an ordinary Work Package. Send → result → accept is tested end to end with a local stand-in provider; see [WORK_EXCHANGE_AUDIT.md](WORK_EXCHANGE_AUDIT.md) |

## Learning memory

`show` listed the topic, level, lessons done and wrong-answer counts; `forget python-basics` removed it and `show`
confirmed. Stored per person in the companion settings folder, never in a project database. The suite covers
correcting, switching off and blocking topics.

## Not verified, and why

- **Answers from a real AI provider through the tutor** were not run. The tutor's provider path uses the person's own `claude` option or a declared CLI. Claude Code itself was verified separately over MCP; the tutor → `claude -p` path was tested only with a local stand-in program.
- **Multimodal** (screenshots, documents): not implemented. The tutor reads text, the clipboard (on request) and the active window title (if allowed). It does not claim more.
- **Language**: tutor answers are in Italian only, while the product's main language is English. Known issue (UX_AUDIT.md).
- A provider's answer is untrusted text. The tutor separates what Relay observed from what the provider claims, and flags instruction-like text (tested). It never reports tests as run unless an observed source says so.
