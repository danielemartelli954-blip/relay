# Codex

**Not tested in a real Codex.** What exists:

```
relay codex-skill                    # preview
relay codex-skill --write            # ~/.agents/skills/project-relay/
relay codex-skill --write --project  # ./.agents/skills/project-relay/
relay agents-md                      # preview an AGENTS.md block; --write appends it
```

The location follows OpenAI's [skills documentation](https://developers.openai.com/codex/skills). Restart Codex, then ask it to use `$project-relay`.
There are no automatic session hooks for Codex. If you try it, please open an issue with what happened.
