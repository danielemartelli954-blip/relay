# Resilience audit

| Scenario | How tested | Result |
|---|---|---|
| Relay killed while a provider is running (tutor send) | Real: started a send to a provider that sleeps, force-killed the Relay process mid-run | **Before**: the provider process kept running, and the package stayed "in progress". **After the fix**: no provider process left (Windows job object) |
| Resume after that crash | Real: sent the same package again | Same package, no duplicate (3 packages before and after), ends `review_needed` with one result |
| Provider stopped by the person or timed out | Test (`test_stop_ends_the_provider_and_the_processes_it_started`) and code | The process tree is ended, and the package is marked `failed` with the reason instead of staying in progress |
| Provider exits with an error | Test | package `failed`, exit code and stderr shown, not hidden |
| Provider cannot start (missing program), or its result cannot be recorded | Test (`test_a_provider_that_cannot_start_leaves_the_package_failed`), added after the independent review | **Before**: the package stayed "in progress". **After**: `failed`, with a readable reason |
| Sending a failed package again | Test (`test_a_package_that_failed_can_be_sent_again`), added after the review | **Before**: refused (failed could not go back to ready). **After**: it goes back to `ready` and runs |
| A stale lock taken over while its old holder still runs | Test (`test_a_lock_taken_over_is_not_removed_by_the_old_holder`), added after the review | the old holder no longer deletes the new lock; a heartbeat keeps a live lock fresh |
| Writer died holding the store lock | Existing test (`test_stale_lock_is_recovered`) | the lock is taken over after 30 s |
| Two writers at once (CLI, MCP, bridge) | Existing test (revision check) | the second write is refused as a conflict, nothing lost |
| Same result sent twice | code (`submit_result`) | the stored result is returned, not a second one |
| Malformed or newer-major package on import | Existing tests (`migrate`) | refused with a message |
| MCP call with a missing argument | Real stdio session | `isError` with the message; the server keeps running |
| Extension not paired / host not registered | Real framed messages | clear refusal |
| No network | Static check: no network imports in the package | everything except provider CLIs works offline; the tutor says which capabilities need a provider |

Retries: Relay never retries a provider on its own. Sending again is the person's choice, and it reuses the same
package. A stuck package can also be moved by hand: `relay work fail`, `block` / `unblock`, `rework`.

Not tested: a full disk, and a crash of the desktop Companion app (not built here).
