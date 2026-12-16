/** Priority state machine for the companion. Pure: no three.js, no DOM, time is passed in (seconds). */

export type Clip =
  | "idle" | "idle_breathing" | "look_around" | "happy" | "wave" | "thinking" | "working" | "waiting"
  | "curious" | "attention" | "concern" | "celebrate" | "sleep" | "wake" | "jump" | "walk" | "run"
  | "drag" | "landing" | "handoff" | "scan";

/** Higher wins. A reaction is interrupted only by one of equal or higher priority. */
export const PRIORITY = {
  idle: 10, activity: 30, hover: 35, click: 40, completion: 60, handoff: 70,
  failure: 80, conflict: 90, critical: 95, drag: 100,
} as const;
export type Kind = keyof typeof PRIORITY;

export interface Reaction { clip: Clip; kind: Kind; then?: Clip[] }

const COOLDOWN: Partial<Record<Kind, number>> = {
  hover: 12, click: 0.8, completion: 8, handoff: 8, failure: 15, conflict: 30,
};

export class Machine {
  base: Clip = "idle";
  private current: (Reaction & { until: number }) | null = null;
  private queue: Clip[] = [];
  private held: Clip | null = null;
  private last = new Map<string, number>();
  private durations: Record<string, number>;

  constructor(durations: Record<string, number>) { this.durations = durations; }

  /** Starts a one-shot reaction. Returns false when it is outranked or cooling down. */
  react(r: Reaction, now: number): boolean {
    if (this.held) return false;
    if (this.current && now < this.current.until && PRIORITY[r.kind] < PRIORITY[this.current.kind]) return false;
    const key = r.kind + ":" + r.clip;
    const before = this.last.get(key);
    if (before !== undefined && now - before < (COOLDOWN[r.kind] ?? 0)) return false;
    this.last.set(key, now);
    this.current = { ...r, until: now + this.durations[r.clip] };
    this.queue = [...(r.then ?? [])];
    return true;
  }

  /** While held (a drag), one looping clip overrides everything. */
  hold(clip: Clip) { this.held = clip; this.current = null; this.queue = []; }

  release(now: number, landing: Clip = "landing") {
    if (!this.held) return;
    this.held = null;
    this.current = { clip: landing, kind: "click", until: now + this.durations[landing] };
  }

  get busy(): boolean { return this.held !== null || this.current !== null; }

  /** The clip that should be playing now. */
  clip(now: number): Clip {
    if (this.held) return this.held;
    while (this.current && now >= this.current.until) {
      const next = this.queue.shift();
      this.current = next
        ? { clip: next, kind: this.current.kind, until: this.current.until + this.durations[next] }
        : null;
    }
    return this.current?.clip ?? this.base;
  }
}
