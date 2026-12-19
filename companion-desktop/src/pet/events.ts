/** Turns snapshots from `relay companion snapshot` into reactions and messages. Pure. */
import type { Clip, Reaction } from "./machine.ts";

export interface Snapshot {
  schema: 1;
  project: string;
  initialized: boolean;
  seq: number;
  events: { seq: number; type: string; failed?: boolean }[];
  sessions: { active: number; waiting: number; idle: number; paused: number; stale: number };
  conflicts: number;
  stale_facts: number;
  autopilot: boolean;
  tasks: { open: number; current: string | null; high: string[] };
  /** Present only once the personal-companion core was used. Counts only, never text. */
  companion?: { pending: number; suggestions: number; acting: boolean; stopped: boolean };
}

export interface Outcome { base: Clip; reactions: (Reaction & { message?: string })[] }

const ON_EVENT: Record<string, Reaction & { message?: string }> = {
  session_started: { clip: "curious", kind: "activity" },
  session_resumed: { clip: "curious", kind: "activity" },
  task_started: { clip: "curious", kind: "activity" },
  task_completed: { clip: "celebrate", kind: "completion", message: "Task completato." },
  checkpoint_created: { clip: "happy", kind: "completion", message: "Ho salvato i progressi." },
  handoff_created: { clip: "handoff", kind: "handoff", message: "Handoff pronto!" },
  handoff_received: { clip: "curious", kind: "handoff", then: ["happy"], message: "È arrivato un handoff." },
  project_state_updated: { clip: "happy", kind: "completion", message: "Relay è aggiornato." },
  verification_completed: { clip: "celebrate", kind: "completion", message: "Verifica completata." },
  resource_conflict_detected: { clip: "attention", kind: "conflict", message: "Due sessioni toccano risorse simili." },
};
const FAILED: Reaction & { message: string } = { clip: "concern", kind: "failure", message: "Una verifica non è passata." };

export function baseClip(s: Snapshot | null): Clip {
  if (!s) return "idle";
  if (s.companion?.stopped) return "idle"; // the stop button wins over everything
  if (s.companion?.acting) return "working";
  if (s.companion && s.companion.pending > 0) return "waiting"; // an action needs the person's approval
  if (s.sessions.waiting > 0) return "waiting";
  if (s.sessions.active > 0) return "working";
  if (s.autopilot) return "scan";
  return "idle";
}

/**
 * `previous` is null on the first snapshot of a connection: history is not replayed,
 * so opening the companion never celebrates things that happened yesterday.
 */
export function interpret(previous: Snapshot | null, next: Snapshot): Outcome {
  const out: Outcome = { base: baseClip(next), reactions: [] };
  if (!previous || previous.project !== next.project) return out;

  const seen = new Set<string>();
  for (const e of next.events) {
    if (e.seq <= previous.seq) continue;
    const r = e.type === "verification_completed" && e.failed ? FAILED : ON_EVENT[e.type];
    if (!r || seen.has(r.clip + r.kind)) continue; // repeated events are grouped
    seen.add(r.clip + r.kind);
    out.reactions.push(r);
  }
  if (next.conflicts > previous.conflicts && !out.reactions.some((r) => r.kind === "conflict"))
    out.reactions.push(ON_EVENT.resource_conflict_detected);
  if (next.stale_facts > previous.stale_facts)
    out.reactions.push({ clip: "thinking", kind: "activity", message: "Un fatto salvato potrebbe essere obsoleto." });
  const c = next.companion, was = previous.companion;
  if (c && c.pending > (was?.pending ?? 0))
    out.reactions.push({ clip: "attention", kind: "handoff", message: "Un'azione aspetta la tua approvazione." });
  if (c && c.suggestions > (was?.suggestions ?? 0))
    out.reactions.push({ clip: "curious", kind: "completion", message: "Ho un suggerimento per te." });
  const fresh = next.tasks.high.filter((t) => !previous.tasks.high.includes(t));
  if (fresh.length)
    out.reactions.push({ clip: "attention", kind: "completion", message: "Nuovo task importante: " + fresh[0] });
  return out;
}

/** True inside the quiet window "HH:MM".."HH:MM"; the window may cross midnight. */
export function inQuietHours(from: string, to: string, at: Date): boolean {
  if (!from || !to || from === to) return false;
  const now = String(at.getHours()).padStart(2, "0") + ":" + String(at.getMinutes()).padStart(2, "0");
  return from < to ? now >= from && now < to : now >= from || now < to;
}
