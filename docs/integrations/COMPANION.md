# Companion and Work Exchange

The Companion (the desktop mascot, `companion` branch) reads `relay companion snapshot`. Work Exchange adds a small,
read-only summary for it. **The mascot itself is not changed** (no new model, animation or look).

## What Work Exchange provides (implemented, in this branch)

`relay work summary` prints JSON, in about 0.6 s from a cold start (0.1 s in process with 200 packages):

```json
{
  "schema": 1,
  "seq": 8,
  "counts": { "incoming": 1, "ready": 1, "in_progress": 1, "blocked": 0, "review_needed": 0, "completed": 1, "failed": 0 },
  "working": [ { "id": "1d0c1b21", "title": "Review retry logic", "provider": "codex" } ],
  "attention": [ { "id": "8ff43da3", "title": "Compare message queues", "status": "incoming" } ],
  "needs_attention": 1
}
```

`working` lists up to 5 packages in progress, `attention` up to 10 that wait for a person (incoming,
review needed, blocked, failed); titles are cut to 80 characters and no other package content is included.

`seq` grows with every Work Exchange event, so a reader can redraw only when it changes; `relay work events --since
<seq>` gives the details.

## Proposed snapshot change (not applied)

`relay companion snapshot` lives on the `companion` branch, which another session was editing during this work,
so it was not touched. The change is three lines in `src/relay/companion.py`, inside the snapshot function:

```python
    try:
        from .work.store import WorkStore
        out["work"] = WorkStore().summary()
    except Exception:  # Work Exchange is optional for the Companion
        out["work"] = None
```

## Suggested reactions (using states the mascot already has)

| Work Exchange | Companion |
|---|---|
| `needs_attention` goes up (a package arrived, a result is waiting, something is blocked) | the existing "needs you" state, with a tooltip "2 work packages need you" |
| a package is `in_progress` | the existing working state, tooltip "Codex: Review retry logic" |
| a result arrives (`result_package.received`) | a short notification, then back to idle |
| nothing pending | unchanged |

Clicking could open the dashboard's **Work between tools** page. None of this is implemented in the Companion yet.
