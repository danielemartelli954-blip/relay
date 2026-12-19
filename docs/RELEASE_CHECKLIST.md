# Release checklist

A release is made by a person. No step below publishes anything by itself, and nothing is published automatically.
Versions follow semantic versioning: while the version is 0.x, a minor version (0.5.0) may change commands or the state
format; a patch version (0.4.1) only fixes. Any change to stored data is listed in CHANGELOG.md with what happens to
existing projects.

Run every command from a clean clone of `main`.

## 1. Version

- [ ] `version` in `pyproject.toml` is the new version.
- [ ] `CHANGELOG.md`: the "Unreleased" heading becomes `## X.Y.Z (date)`.
- [ ] `relay --version` from the built package prints it (step 6).

## 2. Clean build

```
git status                      # nothing uncommitted
python -m venv .release && .release/bin/python -m pip install build twine pip-audit    # Windows: .release\Scripts\python
python -m build --outdir dist .
```

## 3. Test suite

- [ ] CI is green on the release commit: all `test` jobs (Windows, macOS, Ubuntu × Python 3.11, 3.13), `install` jobs and `security`.
- [ ] Locally: `pip install . pytest ruff mypy && ruff check src tests docs examples/adapters && mypy && pytest -q`

## 4. Security checks

- [ ] `pip-audit` reports no known vulnerability (CI job `security`).
- [ ] Private vulnerability reporting is enabled on the repository (Settings, Code security). SECURITY.md depends on it.
- [ ] `git diff <previous tag>..HEAD` scanned for secrets and personal paths.
- [ ] Open security findings in docs/SECURITY_AUDIT.md are resolved or listed as residual risks.

## 5. Packaging

- [ ] `twine check --strict dist/*` passes.
- [ ] The wheel holds `relay/dashboard/static/index.html`, `relay/guide.py`, `relay/codex_skill.md` (CI checks this).
- [ ] The sdist holds no media, `.relay/` folders or other local files: `python -m tarfile -l dist/*.tar.gz`.

## 6. Artifact validation

In a new virtual environment, from the built wheel, never from the source folder:

```
python -m venv /tmp/check && /tmp/check/bin/pip install dist/*.whl
/tmp/check/bin/relay --version
cd <a throwaway project> && /tmp/check/bin/relay init && /tmp/check/bin/relay doctor --full
```

## 7. Release notes

- [ ] Written from CHANGELOG.md: what changed, what to do when upgrading, what is not verified (copy from SUPPORTED_PLATFORMS.md).

## 8. Installation verification

- [ ] `python install.py --dry-run`, then a real install with each method on at least one system (the CI `install` job does venv, pipx and uv on all three).
- [ ] Claude Code: `claude --plugin-dir <repo>` in a throwaway project; the SessionStart hook prints the session id and
  the guidance naming `relay resume`, `relay save` and `relay share`. Check that the `relay` the hook runs is the new
  build (`relay doctor`), not an older one earlier on PATH.
- [ ] "riprendiamo", "salva tutto" and "prepare a handoff" in that project go through Relay (docs/REAL_AGENT_TEST_RESULTS.md).

## 9. Upgrade verification

- [ ] With the previous release, in a throwaway project: `init`, `fact --file`, `task`, `decision`, `checkpoint`.
- [ ] Install the new build; `relay verify --full`, `relay status`, `relay resume` show the same memory.
- [ ] Make a fact stale with the new version, then run the previous version's `relay status`: it still reads the state.
  (Done for 0.4.0 against the unreleased code on 2026-12-16.)

## 10. Final human approval

- [ ] The owner reads this checklist, the release notes and docs/PUBLIC_RELEASE_AUDIT.md and approves in writing.
- [ ] Only then:

```
git tag -a vX.Y.Z -m "Relay X.Y.Z"
git push origin vX.Y.Z
gh release create vX.Y.Z dist/* --title "Relay X.Y.Z" --notes-file <release notes>
```

## Publishing to PyPI (not set up)

Relay is not on PyPI. When it is, use **Trusted Publishing**, so no long-lived token is stored anywhere:

1. On pypi.org, add a "pending publisher" for project `project-relay`: owner `danielemartelli954-blip`, repository
   `relay`, workflow `release.yml`, environment `pypi`.
2. In GitHub, create the environment `pypi` with required reviewers (the owner), so every publish waits for a person.
3. Add `.github/workflows/release.yml`, started only by hand (`workflow_dispatch`), that builds once, uploads the files
   as an artifact, and publishes them in a job with `environment: pypi` and `permissions: id-token: write` using
   `pypa/gh-action-pypi-publish` pinned to a commit SHA. That action creates PEP 740 attestations by default.
4. Publish to TestPyPI first and install from there.

The Companion, if it is distributed as a desktop app, needs its own signing (Windows code signing, Apple notarization)
and a signed updater; that belongs to its own project and release process.
