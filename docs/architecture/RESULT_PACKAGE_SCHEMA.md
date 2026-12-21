# Result Package schema (`relay.result-package` 1.0.0)

The JSON Schema is [docs/protocol/result-package.schema.json](../protocol/result-package.schema.json).

A result keeps three things apart: **what the agent says it did**, **what Relay observed on disk**, and **what a
person decided**. None of them is allowed to stand in for another.

The result from the same scenario. The agent listed `views.py`, which did not change:

```json
{
  "schema": "relay.result-package",
  "schema_version": "1.0.0",
  "result_id": "c1faf0ce-dcec-43ad-8b86-7ab8ff19f930",
  "work_package_id": "567c9f86-266b-40cf-b5ca-e2295aa1bbba",
  "provider": "claude_code",
  "agent": null,
  "status": "completed",
  "summary": "Added the Export button",
  "files_changed": [
    "orders.py",
    "views.py"
  ],
  "tests": {
    "executed": [
      "pytest -q"
    ],
    "passed": [
      "pytest -q: 3 passed"
    ],
    "failed": [],
    "skipped": []
  },
  "decisions": [],
  "assumptions": [],
  "limitations": [],
  "remaining_work": [],
  "artifacts": [],
  "evidence": [],
  "session_reference": null,
  "started_at": "2026-12-18T08:39:40Z",
  "completed_at": "2026-12-18T08:39:41Z",
  "received_at": "2026-12-18T08:39:41Z",
  "observed": {
    "method": "file_hashes",
    "files_changed": [
      "orders.py"
    ],
    "files_added": [],
    "files_removed": [],
    "claimed_but_unchanged": [
      "views.py"
    ],
    "changed_but_unclaimed": [],
    "git_commit_before": null,
    "git_commit_after": null,
    "note": "compared file contents from when work started with now; other sessions may have changed files meanwhile"
  },
  "verification": "agent_reported"
}
```

## How each part is filled

| Part | Written by | Trust |
|---|---|---|
| `status`, `summary`, `files_changed`, `tests` (`executed`, `passed`, `failed`, `skipped`), `decisions`, `limitations`, `remaining_work`, `evidence` | the agent | its own report. Relay did not run the tests. |
| `observed` | Relay, when the result arrives: it hashes the project's files and compares them with the baseline taken at `start` | what really changed on disk, not who changed it |
| `verification` | Relay: `agent_reported` on arrival; `human_accepted` on `relay work accept`; `human_rejected` on `relay work rework` | the person's decision |

An agent that sends its own `observed`, `verification` or `received_at` has them dropped. `claimed_but_unchanged`
and `changed_but_unclaimed` are the quick check: a non-empty list means the report and the disk disagree, or
someone else (another tool, the person) also changed files during the work.

Effect on the package: `completed`, `partial` and `needs_review` → `review_needed`; `blocked` → `blocked`;
`failed` → `failed`. Only a person moves a package to `completed`.

## Limits of `observed`

- It compares file contents (hashes), the same snapshot Relay uses for its memory, so it respects the same ignore
  rules (`.git`, `node_modules`, build folders, files over Relay's size limit).
- Without a project root, or for an imported package that has not been tied to a local project yet, `method` is
  `none` and the lists are empty. `git_commit_before`/`after` are reserved and not filled yet.
- It cannot tell which tool changed a file. If you edit files yourself during the work, they show up as
  `changed_but_unclaimed`.
