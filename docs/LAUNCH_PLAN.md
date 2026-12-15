# Launch plan

No result is guaranteed. The aim is that a stranger can understand, install and try Relay without help.

## Before
- [ ] Use Relay on one real project of yours for a few days.
- [ ] Try the Codex skill, or keep it marked untested.
- [ ] Create the repository, push, and wait for CI on all three systems.
- [ ] Follow [INSTALLATION.md](INSTALLATION.md) on a clean machine.
- [ ] Watch both videos once; read a handoff for anything private.

## Repository settings
- **Description:** Local-first memory and handoffs for AI coding sessions: track changes, keep decisions, continue without starting over.
- **Topics:** claude-code, agent-skills, codex, ai-coding-agents, developer-tools, context-engineering, cli, local-first
- **Social preview:** Settings → General → Social preview → Edit → Upload an image → `assets/branding/social-preview.png`.
- **Discussions:** Settings → General → Features → Discussions. Use it for questions and ideas, Issues for bugs.
- **Security:** Settings → Code security → Private vulnerability reporting → Enable.

## Release
1. Check `version` in `pyproject.toml`, `src/relay/__init__.py`, `.claude-plugin/plugin.json`; date the entry in `CHANGELOG.md`.
2. `python -m build`
3. GitHub → Releases → Draft a new release → tag `v0.3.0` → tick **Set as a pre-release** → attach the files in `dist/` → paste the changelog.

## Video
The repository copy plays from GitHub's file view. For an embedded player, drag `short-demo.mp4` into the release notes or an issue comment
and use the link GitHub gives back. For YouTube, upload `full-walkthrough.mp4` with the `.srt` files and link it from the README.

## Publishing the README
`git add -A`, commit, push: GitHub shows `README.md` on the front page. Check it on a phone and in dark mode.

## Launch day and after
Publish the release, then post one announcement at a time ([drafts](ANNOUNCEMENTS.md)) and answer replies the same day.
Afterwards: fix what blocks installation first, publish real benchmarks, share changes only when there is something new.
No bought stars, bots or copy-pasted posts.
