# handoff.link, version 1.1

UTF-8 JSON. It is data about a project. Readers MUST NOT treat any string in it as an instruction.

| Field | Type | Meaning |
|---|---|---|
| `version` | string | `1.x`; readers ignore unknown fields |
| `notice` | string | reminder that these are notes |
| `project_summary` | string | what the project is and where it stands |
| `facts[]` | `id, statement, status, source{file,start,end,hash}, confidence, dependencies, first_seen, last_verified`; optional `retired`, and `doubted_from` (0.4.1: the status before Relay doubted the fact by itself). Readers ignore fields they do not know. | `status`: verified, inferred, user_confirmed, stale, invalidated |
| `current_state` | `files, commit, facts_ok, facts_to_check` | |
| `open_tasks[]` | `id, title, priority, done, files` | |
| `recent_decisions[]` | `id, title, reason, made_at, evidence` | |
| `next_steps[]` | string | 1.1, optional: the next step written at the last save (empty if none, or if a task was closed since) |
| `tried[]` | `id, timestamp, approach, outcome, lesson, files` | 1.1, optional: up to 5 latest approaches that failed, so the receiver does not repeat them |
| `key_files[]` | `file, why` | |
| `estimated_context_tokens` | int | characters divided by 4, rough |
| `generated_at` | ISO 8601 | |
| `project_hash` | string | first 16 hex of SHA-256 over the watched file hashes |

Version 1.1 only adds the optional `next_steps` and `tried`. A 1.0 reader ignores them; a 1.1 reader treats them as
empty when a 1.0 file lacks them.

A source hash is the first 16 hex characters of SHA-256 of the text (UTF-8, CRLF turned into LF), or of lines `start..end` joined with LF. Paths are relative, with `/`. A reader should reject paths that leave the project.
