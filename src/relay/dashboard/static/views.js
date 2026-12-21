// The pages. Each returns DOM nodes built from what the API reports.
import { api, h, icon, action, ask, toast, when, chip, empty, LABELS } from "./ui.js";

const head = (title, subtitle, ...controls) => h("div", { class: "head" },
  h("div", {}, h("h1", {}, title), subtitle ? h("p", { class: "muted" }, subtitle) : null), h("div", { class: "row" }, controls));
const section = (title, ...body) => h("section", {}, h("h2", {}, title), body);
const panel = (title, ...body) => h("section", { class: "panel" }, h("h2", {}, title), body);
const rows = (items) => h("ul", { class: "list-plain" }, items);
const meta = (pairs) => h("dl", { class: "meta" }, pairs.filter(([, v]) => v !== "" && v !== null && v !== undefined)
  .map(([k, v]) => [h("dt", {}, k), h("dd", {}, v)]));
const table = (heads, body) => h("table", { class: "stack" }, h("thead", {}, h("tr", {}, heads.map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, body));

const noProjects = () => empty("No project yet",
  h("p", {}, "Relay shows the projects initialized on this computer. In a project folder, run:"),
  h("pre", {}, "relay init"), h("p", { class: "muted" }, "Then reload this page. Nothing here is sample data."),
  h("p", {}, h("a", { href: "#/guide" }, "New to Relay? Open the step-by-step guide.")));

// Run a change, say so, and redraw from the stored state.
async function change(app, name, args, message, project) {
  await app.act(name, args, project);
  toast(message);
  await app.refresh();
}
const button = (app, label, work, attrs) => (app.meta.readonly ? null : action(label, work, attrs));

// ----- overview -----
function chart(activity, range) {
  const total = (b) => Object.values(b.counts).reduce((a, c) => a + c, 0);
  const max = Math.max(1, ...activity.map(total));
  const used = [...new Set(activity.flatMap((b) => Object.keys(b.counts)))];
  if (!used.length) return h("p", { class: "muted" }, "No recorded activity in this period.");
  const busy = activity.filter(total);
  if (busy.length < 3) {
    const sums = {};
    busy.forEach((b) => Object.entries(b.counts).forEach(([k, v]) => { sums[k] = (sums[k] || 0) + v; }));
    return h("p", {}, `${busy.reduce((a, b) => a + total(b), 0)} recorded events in this period: `,
      Object.entries(sums).map(([k, v]) => `${(LABELS[k] || k).toLowerCase()} (${v})`).join(", "), ".");
  }
  const tick = (label) => (range === "24h" ? `${label.slice(11)}:00` : label);
  const describe = (b) => `${tick(b.label)} UTC: ` + (Object.entries(b.counts).map(([k, v]) => `${v} ${LABELS[k] || k}`).join(", ") || "nothing");
  return [
    h("div", { class: "chart", role: "img", "aria-label": `Recorded events per ${range === "24h" ? "hour" : "day"}. ${activity.filter(total).map(describe).join(". ")}` },
      activity.map((b) => h("div", { class: "bar", title: describe(b) }, Object.entries(b.counts).map(([k, v]) => {
        const part = h("i", { class: `c-${k}` });
        part.style.height = `${(v / max) * 100}%`;
        return part;
      })))),
    h("div", { class: "axis small muted" }, h("span", {}, tick(activity[0].label)), h("span", {}, `tallest bar: ${max} events`), h("span", {}, tick(activity.at(-1).label))),
    h("div", { class: "legend small" }, used.map((k) => h("span", {}, h("i", { class: `c-${k}` }), LABELS[k] || k))),
  ];
}

const feed = (app, items) => rows(items.map((r) => h("li", {},
  h("div", { class: "grow" }, h("a", { href: "#/timeline", onclick: () => app.select(r.project) }, r.text),
    h("div", { class: "small muted" }, `${r.project_name} · ${LABELS[r.category] || r.category}`)),
  h("time", { class: "small muted", datetime: r.time }, when(r.time)))));

function review(app, project, ref) {
  app.select(project);
  app.filter.memory = ref;
  app.filter.tab = "all";
  app.go("#/memory");
}

const KIND = { unverified: "not checked yet" };

// Items that changed or need a person, apart from notes nobody has confirmed yet (many, rarely urgent).
const urgent = (items) => items.filter((i) => i.kind !== "unverified");

function inboxList(app, all) {
  const items = urgent(all);
  const unconfirmed = all.length - items.length;
  const later = unconfirmed ? h("p", { class: "small muted" }, `${unconfirmed} note${unconfirmed > 1 ? "s" : ""} not confirmed yet (written by Relay or an agent): `,
    h("a", { href: "#/inbox" }, "review them")) : null;
  if (!items.length) return [h("p", { class: "muted" }, "Nothing changed that needs you."), later];
  return [rows(items.slice(0, 8).map((item) => h("li", {},
    h("div", { class: "grow" }, h("div", {}, chip(KIND[item.kind] || item.kind, "warn"), " ", item.title),
      h("div", { class: "small muted" }, `${item.project_name} · ${item.why}`)),
    h("div", { class: "row" },
      item.kind === "fact" ? button(app, "Confirm", () => change(app, "fact_confirm", { fact: item.ref }, `${item.ref} confirmed`, item.project), { title: "I checked it: it is still true" }) : null,
      h("button", { class: "btn quiet", onclick: () => review(app, item.project, item.ref) }, "Review"))))),
    items.length > 8 ? h("p", { class: "small muted" }, `${items.length - 8} more: see Needs attention.`) : null, later];
}

// What to show as "next" when no task is ready: none at all is not the same as all blocked.
const noNext = (p) => (p.open_tasks ? "every open task is blocked or waiting" : "no open tasks");
// The project description is the first line of its README: show it as text, without Markdown marks.
const plain = (text) => String(text || "").replace(/[`*_#>]/g, "").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").trim();
// A decision found in a comment or a decision record has no stated reason: show where it came from.
const decided = (d) => {
  const m = /^(recorded in|comment in) (.*)$/.exec(d.reason || "");
  return m ? `${d.title} (from ${m[2]})` : d.reason ? `${d.title}, because ${d.reason}` : d.title;
};

function projectCard(app, p) {
  const star = app.meta.readonly ? null : action(icon("star"), () => change(app, "favorite", { on: !p.favorite }, p.favorite ? "Unpinned" : "Pinned", p.id),
    { class: "quiet", "aria-label": p.favorite ? `Unpin ${p.name}` : `Pin ${p.name}`, "aria-pressed": String(p.favorite) });
  if (p.state !== "ok") {
    return h("article", { class: "panel card" }, h("div", { class: "title" }, h("h3", {}, p.name), chip(p.state === "missing" ? "not found" : "cannot read", "error")),
      h("p", { class: "small muted" }, p.path), h("p", { class: "small" }, p.error || "The folder or its .relay state is no longer there."));
  }
  return h("article", { class: "panel card" },
    h("div", { class: "title" }, h("h3", {}, h("a", { href: `#/project/${p.id}`, onclick: () => app.select(p.id) }, p.name)), star),
    p.description ? h("p", { class: "small muted" }, plain(p.description)) : null,
    h("div", { class: "row" }, p.technologies.map((t) => chip(t)),
      p.to_check ? chip(`${p.to_check} to check`, "warn") : chip(`${p.facts} facts`),
      p.autopilot ? chip("autopilot running", "ok") : null),
    meta([["Open tasks", `${p.open_tasks}${p.blocked ? ` (${p.blocked} blocked)` : ""}`], ["Next", p.next_task || noNext(p)],
      ["Last activity", p.last_event ? `${p.last_event.text} · ${when(p.last_event.time)}` : "none"], ["Handoff", p.handoff ? "written" : "none yet"]]));
}

const PROMPT = "Use relay to resume this project: run relay resume, tell me where things stand and the next step, then wait.";
const HOW = [
  ["Save when you stop", "/relay save in Claude Code, or relay save \"where things stand\" --next \"what comes next\""],
  ["Resume when you come back", "/relay in Claude Code, or relay resume: the last save, what changed, the next step"],
  ["Hand over", "/relay handoff, or relay share: one file for another session, agent or person"],
];
const remember = (key, value) => { try { return value === undefined ? localStorage.getItem(key) : localStorage.setItem(key, value); } catch { return null; } };

function howItWorks() {
  if (remember("relay.howto") === "hidden") return null;
  const node = h("section", { class: "panel howto" },
    h("div", { class: "title" }, h("h2", {}, "How Relay works"),
      h("button", { class: "btn quiet", onclick: () => { remember("relay.howto", "hidden"); node.remove(); } }, "Hide")),
    h("ol", { class: "steps" }, HOW.map(([title, text]) => h("li", {}, h("b", {}, title), h("span", { class: "small muted" }, text)))),
    h("p", { class: "small muted" }, "Notes live in a .relay folder inside your project. They are notes, not orders: the agent checks them against the code. ",
      h("a", { href: "#/guide" }, "Step-by-step guide")));
  return node;
}

function copyPrompt() {
  return h("button", { class: "btn primary", title: PROMPT, onclick: async () => {
    try { await navigator.clipboard.writeText(PROMPT); toast("Copied: paste it to your agent"); } catch { toast("Copy is not allowed here: type /relay in Claude Code instead", true); }
  } }, "Copy the message for your agent");
}

function nextCard(p) {
  const saved = p.last_save;
  return h("section", { class: "panel hero" },
    h("div", { class: "small muted" }, `${p.name} · next step${p.next_source ? `, ${p.next_source}` : ""}`),
    h("p", { class: "next" }, p.next_task || noNext(p)),
    meta([["Last save", saved ? `“${saved.note}”, ${when(saved.time)}` : "none yet: save when you stop, so the next session knows where you were"],
      ["Since then", saved ? (saved.since ? `${saved.since} recorded change${saved.since === 1 ? "" : "s"}` : "nothing recorded") : null]]),
    h("div", { class: "row" }, copyPrompt(), h("a", { class: "btn", href: "#/context" }, "See what the agent will read")));
}

async function overview(app) {
  if (!app.meta.projects.length) return noProjects();
  const range = app.filter.range || "7d";
  const data = await api(`/api/overview?range=${range}`);
  const ready = app.meta.projects.filter((p) => p.state === "ok");
  const sum = (key) => ready.reduce((a, p) => a + p[key], 0);
  const last = app.project;
  const stat = (value, label) => h("div", { class: "stat" }, h("b", {}, String(value)), h("span", { class: "muted small" }, label));
  const unreadable = app.meta.projects.length - ready.length;

  const running = ready.filter((p) => p.autopilot).length;
  return [
    head("Where things stand", "Relay keeps notes on your project between AI coding sessions. Nothing leaves this computer."),
    last ? nextCard(last) : null,
    howItWorks(),
    h("div", { class: "stats" }, stat(urgent(data.inbox).length, "to look at"), stat(sum("open_tasks"), "open tasks"),
      stat(sum("to_check"), "notes to check again"), stat(data.changes_7d, "file changes this week"),
      app.meta.projects.length > 1 ? stat(app.meta.projects.length, unreadable ? `projects (${unreadable} unreadable)` : "projects") : null,
      running ? stat(running, "autopilot running") : null),
    h("div", { class: "split" },
      panel(`Needs your attention (${urgent(data.inbox).length})`, data.inbox.length ? inboxList(app, data.inbox)
        : h("p", { class: "muted" }, "Nothing to review. Facts whose code changed, unchecked tasks and received handoffs appear here.")),
      panel("Activity", h("div", { class: "segment", role: "group", "aria-label": "Period" },
        ["24h", "7d", "30d"].map((r) => h("button", { class: "btn", "aria-pressed": String(r === range), onclick: () => { app.filter.range = r; app.go("#/overview"); } }, r))), chart(data.activity, range))),
    section("Projects", h("div", { class: "cards" }, ready.map((p) => projectCard(app, p)))),
    section("Recent activity", data.recent.length ? feed(app, data.recent) : h("p", { class: "muted" }, "Nothing recorded yet.")),
  ];
}

// ----- projects -----
async function projects(app) {
  if (!app.meta.projects.length) return noProjects();
  const list = h("div", { class: "cards" });
  const search = h("input", { type: "search", placeholder: "Filter by name, path or language", "aria-label": "Filter projects", value: app.filter.projects || "" });
  const sort = h("select", { "aria-label": "Sort", value: app.filter.sort || "name" },
    [["name", "Sort by name"], ["recent", "Recent activity"], ["tasks", "Most open tasks"]].map(([v, t]) => h("option", { value: v }, t)));
  const view = h("button", { class: "btn", "aria-pressed": String(app.filter.list === true) }, "List view");
  const draw = () => {
    app.filter.projects = search.value;
    app.filter.sort = sort.value;
    const q = search.value.toLowerCase();
    const found = app.meta.projects.filter((p) => `${p.name} ${p.path} ${(p.technologies || []).join(" ")}`.toLowerCase().includes(q));
    if (sort.value === "recent") found.sort((a, b) => (b.last_event?.time || "").localeCompare(a.last_event?.time || ""));
    else if (sort.value === "tasks") found.sort((a, b) => (b.open_tasks || 0) - (a.open_tasks || 0));
    else found.sort((a, b) => Number(b.favorite) - Number(a.favorite) || a.name.localeCompare(b.name));
    list.className = app.filter.list ? "cards list" : "cards";
    list.replaceChildren(...found.map((p) => projectCard(app, p)));
    if (!found.length) list.append(h("p", { class: "muted" }, "No project matches."));
  };
  search.addEventListener("input", draw);
  sort.addEventListener("change", draw);
  view.addEventListener("click", () => { app.filter.list = !app.filter.list; view.setAttribute("aria-pressed", String(app.filter.list)); draw(); });
  draw();
  return [head("Projects", "Initialized on this computer. Add one with relay init in its folder."), h("div", { class: "row" }, search, sort, view), list];
}

// ----- memory -----
const STATUS = { verified: ["verified", "ok"], user_confirmed: ["confirmed by you", "ok"], inferred: ["not checked yet", ""], stale: ["stale", "warn"], invalidated: ["source gone", "error"] };
const moved = (f) => f.holds && f.holds !== "same";

function factRow(app, f) {
  const [label, tone] = f.retired ? ["retired", ""] : moved(f) && !["stale", "invalidated"].includes(f.status) ? ["source changed", "warn"] : STATUS[f.status];
  const range = f.source?.start ? `:${f.source.start}${f.source.end && f.source.end !== f.source.start ? `-${f.source.end}` : ""}` : "";
  return h("details", { class: "item" }, h("summary", {}, chip("fact"), h("span", { class: "grow" }, f.statement), chip(label, tone)),
    h("div", { class: "body" }, meta([["Id", f.id], ["Source", f.source ? `${f.source.file}${range}` : "no file: nothing watches it"], ["Content hash", f.source?.hash], ["First noted", when(f.first_seen)],
      ["Last verified", when(f.last_verified)], ["Confidence", f.confidence], ["Depends on", f.dependencies.join(", ")]]),
    f.excerpt ? [h("p", { class: "small muted" }, "Evidence, as the file reads now"), h("pre", {}, f.excerpt)] : null,
    h("div", { class: "row" },
      button(app, "Confirm", () => change(app, "fact_confirm", { fact: f.id }, `${f.id} confirmed`), { title: "I checked it: watch the source as it is now" }),
      button(app, "Edit", async () => {
        const values = await ask(`Reword ${f.id}`, { text: "The source stays. The old wording is kept in Activity. The fact counts as confirmed by you.", fields: [{ name: "statement", label: "Statement", value: f.statement }], ok: "Save" });
        if (values) await change(app, "fact_edit", { fact: f.id, ...values }, `${f.id} reworded`);
      }),
      f.retired ? null : button(app, "Retire", async () => {
        if (await ask(`Retire ${f.id}?`, { text: "Sessions and handoffs will no longer receive it. The fact, its source and its dates stay stored; Confirm brings it back.", ok: "Retire", danger: true })) {
          await change(app, "fact_retire", { fact: f.id }, `${f.id} retired`);
        }
      }, { class: "danger" }))));
}

function decisionRow(d) {
  return h("details", { class: "item" }, h("summary", {}, chip("decision"), h("span", { class: "grow" }, d.title), d.superseded_by ? chip(`replaced by ${d.superseded_by}`) : chip("current", "ok")),
    h("div", { class: "body" }, meta([["Id", d.id], ["Why", d.reason], ["Rejected options", d.alternatives.join("; ")], ["Author", d.author], ["Commit", d.commit],
      ["Recorded", when(d.made_at)], ["Code", d.evidence.map((e) => `${e.file}${e.start ? `:${e.start}` : ""}`).join(", ")]])));
}

const PRIORITY = { high: 0, medium: 1, low: 2 };
function taskRow(app, t) {
  const tone = t.state === "blocked" ? "warn" : t.state === "done" && t.tested ? "ok" : "";
  const act = async (name, title, options, message) => {
    const values = await ask(title, options);
    if (values) await change(app, name, { task: t.id, ...values }, message);
  };
  return h("details", { class: "item" }, h("summary", {}, chip("task"), h("span", { class: "grow" }, t.title), t.done ? null : chip(`${t.priority} priority`), chip(t.state === "done" && !t.tested ? "done, not verified" : t.state, tone)),
    h("div", { class: "body" }, meta([["Id", t.id], ["Blocked by", t.blocker], ["After", t.after.join(", ")], ["Files", t.files.join(", ")], ["Created", when(t.created_at)],
      ["Closed", t.closed_at ? when(t.closed_at) : ""], ["Checked by", t.tested]]),
    t.done ? null : h("div", { class: "row" },
      button(app, "Mark done", () => act("task_done", `Close ${t.id}`, { fields: [{ name: "tested", label: "How did you check it? (leave empty if you did not)", required: false }], ok: "Close task" }, `${t.id} done`), { class: "primary" }),
      button(app, "Block", () => act("task_block", `Block ${t.id}`, { fields: [{ name: "reason", label: "What stops it?" }], ok: "Block" }, `${t.id} blocked`)),
      button(app, "Drop", () => act("task_drop", `Drop ${t.id}?`, { text: "The task is closed as abandoned. It cannot be reopened.", ok: "Drop", danger: true }, `${t.id} dropped`), { class: "danger" }))));
}

function adder(app, label, name, title, fields) {
  return button(app, label, async () => {
    const values = await ask(title, { fields });
    if (values) await change(app, name, values, "Saved");
  });
}
const addTask = (app) => adder(app, "Add task", "task_add", "New task", [{ name: "title", label: "Title" }, { name: "priority", label: "Priority", options: ["high", "medium", "low"], value: "medium" }]);
const addDecision = (app) => adder(app, "Add decision", "decision_add", "New decision", [{ name: "title", label: "What was decided" }, { name: "reason", label: "Why" }]);
const addFact = (app) => adder(app, "Add fact", "fact_add", "New fact", [{ name: "statement", label: "Statement" }, { name: "file", label: "Source file, relative to the project (optional)", required: false }]);

const MEMORY_TABS = {
  all: ["All", () => true],
  facts: ["Facts", (x) => x.kind === "fact"],
  decisions: ["Decisions", (x) => x.kind === "decision"],
  tasks: ["Tasks", (x) => x.kind === "task"],
  attention: ["Needs checking", (x) => x.kind === "fact" && !x.item.retired && (["stale", "invalidated"].includes(x.item.status) || moved(x.item))],
  confirmed: ["Confirmed", (x) => x.kind === "fact" && !x.item.retired && !moved(x.item) && ["verified", "user_confirmed"].includes(x.item.status)],
};

function memoryList(app, data, fixed) {
  const all = [
    ...[...data.tasks].sort((a, b) => Number(a.done) - Number(b.done) || PRIORITY[a.priority] - PRIORITY[b.priority]).map((t) => ({ kind: "task", item: t, text: `${t.title} ${t.files.join(" ")} ${t.state} ${t.id}` })),
    ...[...data.decisions].reverse().map((d) => ({ kind: "decision", item: d, text: `${d.title} ${d.reason} ${d.alternatives.join(" ")} ${d.id}` })),
    ...data.facts.map((f) => ({ kind: "fact", item: f, text: `${f.statement} ${f.source?.file || ""} ${f.status} ${f.id}` })),
  ];
  const draw = { task: (t) => taskRow(app, t), decision: decisionRow, fact: (f) => factRow(app, f) };
  const list = h("div");
  const search = h("input", { type: "search", placeholder: "Filter by content, file, status or id", "aria-label": "Filter memory", value: fixed ? "" : app.filter.memory || "" });
  let tab = fixed || app.filter.tab || "all";
  const tabs = fixed ? null : h("div", { class: "row", role: "group", "aria-label": "Kind" }, Object.entries(MEMORY_TABS).map(([key, [label]]) =>
    h("button", { class: "btn", "data-tab": key, onclick: () => { tab = key; app.filter.tab = key; update(); } }, label)));
  const update = () => {
    if (!fixed) app.filter.memory = search.value;
    tabs?.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tab === tab)));
    const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    // An id (f1, t2, d3) finds exactly that item.
    const byId = words.length === 1 && /^[ftd]\d+$/.test(words[0]) ? all.filter((x) => x.item.id === words[0]) : [];
    const found = all.filter((x) => MEMORY_TABS[tab][1](x) && (byId.length ? byId.includes(x) : words.every((w) => x.text.toLowerCase().includes(w))));
    list.replaceChildren(...found.map((x) => draw[x.kind](x.item)));
    if (found.length === 1 && byId.length) list.firstChild.open = true;
    if (!found.length) list.append(h("p", { class: "muted" }, all.length ? "Nothing matches." : "Nothing recorded yet."));
  };
  search.addEventListener("input", update);
  update();
  return [tabs, search, list];
}

async function memory(app) {
  const p = app.project;
  if (!p) return noProjects();
  const data = await api(`/api/project?id=${p.id}`);
  return [head("Memory", `What Relay remembers about ${p.name}, with where it came from.`, addTask(app), addDecision(app), addFact(app)), memoryList(app, data)];
}

// ----- timeline -----
async function timelineList(app, only) {
  const all = await api("/api/timeline");
  const list = h("div");
  const search = h("input", { type: "search", placeholder: "Search text or file", "aria-label": "Search activity" });
  const project = only ? null : h("select", { "aria-label": "Project" }, h("option", { value: "" }, "All projects"),
    app.meta.projects.filter((p) => p.state === "ok").map((p) => h("option", { value: p.id }, p.name)));
  const category = h("select", { "aria-label": "Category" }, h("option", { value: "" }, "All categories"), Object.entries(LABELS).map(([v, t]) => h("option", { value: v }, t)));
  const from = h("input", { type: "date" });
  const to = h("input", { type: "date" });
  const draw = () => {
    const q = search.value.toLowerCase();
    const wanted = only || project.value;
    const found = all.filter((r) => (!wanted || r.project === wanted) && (!category.value || r.category === category.value)
      && (!from.value || r.time.slice(0, 10) >= from.value) && (!to.value || r.time.slice(0, 10) <= to.value)
      && `${r.text} ${r.files.join(" ")}`.toLowerCase().includes(q));
    const days = new Map();
    for (const r of found) days.set(r.time.slice(0, 10), [...(days.get(r.time.slice(0, 10)) || []), r]);
    list.replaceChildren(...[...days].map(([day, items]) => h("section", {}, h("h3", {}, day), rows(items.map((r) => h("li", {},
      h("span", { class: "chip" }, LABELS[r.category] || r.category),
      h("div", { class: "grow" }, r.text, only ? null : h("div", { class: "small muted" }, r.project_name),
        r.files.length ? h("details", {}, h("summary", { class: "small muted" }, `${r.files.length} files`), h("div", { class: "mono" }, r.files.join(", "))) : null),
      h("time", { class: "small muted", datetime: r.time }, when(r.time))))))));
    if (!found.length) list.append(h("p", { class: "muted" }, all.length ? "No event matches." : "Nothing recorded yet."));
  };
  for (const control of [search, project, category, from, to]) control?.addEventListener("input", draw);
  draw();
  return [h("div", { class: "row" }, search, project, category, h("label", { class: "row small muted" }, "From", from), h("label", { class: "row small muted" }, "to", to)), list];
}

async function timeline(app) {
  return [head("Activity", "Events Relay recorded. Times are yours, days are UTC. This is not the Git history."), await timelineList(app)];
}

// ----- handoffs -----
function handoffPreview(handoff) {
  let link;
  try { link = JSON.parse(handoff.text); } catch { return h("p", { class: "alert" }, "handoff.link is not readable."); }
  const download = () => {
    const url = URL.createObjectURL(new Blob([handoff.text], { type: "application/json" }));
    h("a", { href: url, download: "handoff.link" }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  return [meta([["Summary", link.project_summary], ["Written", when(link.generated_at)], ["File", ".relay/handoff.link, in the project folder (Copy file location gives the full path)"],
    ["Size", `about ${link.estimated_context_tokens} tokens (estimated)`],
    ["Contains", [[link.facts.length, "fact"], [link.open_tasks.length, "open task"], [link.recent_decisions.length, "decision"],
      [(link.tried || []).length, "failed attempt"]].map(([n, word]) => `${n} ${word}${n === 1 ? "" : "s"}`).join(", ")],
    ["Next step", (link.next_steps || [])[0] || "none saved"]]),
  h("div", { class: "row" },
    action("Copy file location", async () => { await navigator.clipboard.writeText(handoff.path); toast("Location copied"); }),
    h("button", { class: "btn", onclick: download }, "Download")),
  h("details", {}, h("summary", {}, "Facts, tasks and decisions included"),
    rows([...link.facts.map((f) => h("li", {}, chip("fact"), h("span", { class: "grow" }, f.statement), h("span", { class: "small muted" }, f.status))),
      ...link.open_tasks.map((t) => h("li", {}, chip("task"), h("span", { class: "grow" }, t.title), h("span", { class: "small muted" }, t.priority))),
      ...link.recent_decisions.map((d) => h("li", {}, chip("decision"), h("span", { class: "grow" }, d.title)))])),
  h("details", {}, h("summary", {}, "Raw file"), h("pre", {}, handoff.text))];
}

async function handoffs(app) {
  const p = app.project;
  if (!p) return noProjects();
  const data = await api(`/api/project?id=${p.id}`);
  const history = (await api("/api/timeline")).filter((r) => r.category === "handoff" && r.project === p.id);
  const incoming = h("textarea", { "aria-label": "Received handoff", placeholder: "Paste the contents of a handoff.link you received" });
  const file = h("input", { type: "file", "aria-label": "Or choose the file", accept: ".link,.json" });
  file.addEventListener("change", async () => { incoming.value = file.files[0] ? await file.files[0].text() : ""; });
  const result = h("div", { "aria-live": "polite" });
  const check = action("Check against this project", async () => {
    result.replaceChildren();
    if (!incoming.value.trim()) throw new Error("Paste a handoff or choose a file first.");
    const { problems } = await app.act("handoff_check", { text: incoming.value });
    result.replaceChildren(...(problems.length
      ? [h("p", {}, chip(`${problems.length} to check`, "warn")), rows(problems.map((x) => h("li", {}, x)))]
      : [h("p", {}, chip("still matches this project", "ok"))]));
  });
  const keep = button(app, "Keep it", async () => {
    if (!incoming.value.trim()) throw new Error("Paste a handoff or choose a file first.");
    const { name, problems } = await app.act("handoff_receive", { text: incoming.value });
    toast(`Kept as ${name}${problems.length ? `, ${problems.length} to check` : ""}`);
    await app.refresh();
  }, { title: "Store it in .relay/received/ so it can be reviewed and imported" });
  const received = await api(`/api/received?id=${p.id}`);
  const importer = (r) => button(app, r.imported ? "Imported" : "Review and import", async () => {
    const { items } = await app.act("handoff_import", { name: r.name });
    if (!items.length) { toast("Nothing new: every task and decision is already here"); return; }
    if (await ask(`Import from ${r.name}?`, { text: `These are added as new items. Facts are never imported: they were checked against the sender's copy, not yours.\n\n${items.join("\n")}`, ok: `Import ${items.length}` })) {
      await change(app, "handoff_import", { name: r.name, write: true }, `${items.length} item(s) imported`);
    }
  }, r.imported ? { disabled: "" } : { class: "primary" });
  const create = button(app, "Create handoff", async () => {
    const values = await ask("Create a handoff", { text: "Relay updates its memory, then writes .relay/handoff.link, replacing the previous one.", fields: [{ name: "summary", label: "What is this project and where does it stand?" }], ok: "Create" });
    if (values) await change(app, "handoff_create", values, "Handoff written");
  }, { class: "primary" });
  return [head("Hand over", `Pass ${p.name} to another session, person or agent in one file (.relay/handoff.link). Read it before you send it.`, create),
    panel("Current handoff", data.handoff ? handoffPreview(data.handoff) : h("p", { class: "muted" }, "None yet. Create one to see exactly what it contains.")),
    panel("Check a received handoff", h("p", { class: "muted small" }, "It is treated as untrusted notes: compared with the code here and never obeyed. Keep it to review it later; importing adds only its tasks and decisions, after you see them."), incoming, h("div", { class: "row" }, file, check, keep), result),
    panel(`Received (${received.length})`, received.length ? rows(received.map((r) => h("li", {},
      h("div", { class: "grow" }, r.error ? [chip("unreadable", "error"), " ", r.name] : [r.summary, h("div", { class: "small muted" }, `${r.name} · ${r.tasks.length} tasks, ${r.decisions.length} decisions, ${r.facts} facts (facts are not imported)`)]),
      r.error ? null : importer(r)))) : h("p", { class: "muted" }, "Nothing received yet.")),
    section("History", history.length ? feed(app, history) : h("p", { class: "muted" }, "No handoff recorded yet. Handoffs written by earlier versions are not listed."))];
}

// ----- context inspector -----
async function context(app) {
  const p = app.project;
  if (!p) return noProjects();
  const level = app.filter.level || "standard";
  const budget = app.filter.budget || "";
  const data = await api(`/api/context?id=${p.id}&level=${level}${budget ? `&budget=${budget}` : ""}`);
  const input = h("input", { type: "number", min: "1", max: "100000", value: budget, placeholder: "no limit", "aria-label": "Token budget" });
  const form = h("form", { class: "row", onsubmit: (e) => { e.preventDefault(); app.filter.budget = input.value; app.go("#/context"); } },
    h("div", { class: "segment", role: "group", "aria-label": "Detail" }, [["tiny", "Tiny"], ["standard", "Standard"], ["deep", "Detailed"]].map(([v, t]) =>
      h("button", { type: "button", class: "btn", "aria-pressed": String(v === level), onclick: () => { app.filter.level = v; app.go("#/context"); } }, t))),
    h("label", { class: "row small muted" }, "Token budget", input), h("button", { class: "btn" }, "Apply"));
  const pref = (key, mode, label) => button(app, label, () => change(app, "context_pref", { key, mode }, "Context preference saved"));
  const included = data.items.filter((i) => i.included).length;
  const list = data.items.length ? table(["Item", "Source", "Why", "Tokens", ""], data.items.map((i) => h("tr", { class: i.included ? "" : "off" },
    h("td", {}, chip(i.included ? "included" : "left out", i.included ? "ok" : ""), " ", i.text), h("td", { class: "small" }, i.source), h("td", { class: "small" }, i.reason),
    h("td", {}, String(i.tokens)),
    h("td", {}, h("div", { class: "row" }, i.pinned || i.excluded ? pref(i.key, "clear", i.pinned ? "Unpin" : "Restore")
      : [pref(i.key, "pin", "Pin"), pref(i.key, "exclude", "Exclude")])))))
    : h("p", { class: "muted" }, "Nothing is recorded yet, so a session gets only the header.");
  const diff = (title, items) => (items.length ? [h("h3", {}, `${title} (${items.length})`), rows(items.map((x) => h("li", {}, x)))] : null);
  const c = data.comparison;
  return [head("What the agent reads", `What relay brief gives the next ${p.name} session${budget ? ", cut to your budget here" : ""}.`), form,
    panel("The brief", h("p", { class: "small muted" }, `About ${data.tokens} tokens (${data.method}). ${included} of ${data.items.length} items included.`), h("pre", {}, data.text),
      h("div", { class: "row" }, action("Copy", async () => { await navigator.clipboard.writeText(data.text); toast("Brief copied"); }))),
    section("Included and left out", list),
    section("Since the last brief given at this level", !c ? h("p", { class: "muted" }, "No brief has been given at this level yet, so there is nothing to compare.")
      : [h("p", { class: "small muted" }, when(c.since)), diff("New", c.added), diff("Removed", c.removed), diff("Updated", c.updated),
        c.added.length || c.removed.length || c.updated.length ? null : h("p", { class: "muted" }, "No difference.")])];
}

// ----- one project -----
const PROJECT_TABS = [["", "Overview"], ["architecture", "Architecture"], ["activity", "Activity"], ["memory", "Memory"], ["tasks", "Tasks"], ["decisions", "Decisions"], ["handoff", "Handoffs"], ["configuration", "Configuration"]];

function checks(p) {
  const result = h("div", { "aria-live": "polite" });
  const run = action("Check sources now", async () => {
    result.replaceChildren(h("p", { class: "muted" }, "Reading the watched files…"));
    try {
      const data = await api(`/api/check?id=${p.id}`);
      const found = [
        data.to_check.length ? h("li", {}, `Can no longer be trusted: ${data.to_check.join(", ")}`) : null,
        data.done_but_untested.length ? h("li", {}, `Done but never tested: ${data.done_but_untested.join(", ")}`) : null,
        ...data.drift.map((x) => h("li", {}, x))].filter(Boolean);
      result.replaceChildren(found.length ? rows(found) : h("p", {}, chip("facts, decisions and documented paths match the code", "ok")));
    } catch (error) { result.replaceChildren(); throw error; }
  });
  return panel("Verify and drift", h("p", { class: "small muted" }, "Compares facts, decisions and documented paths with the files. Saves nothing."), h("div", { class: "row" }, run), result);
}

function architecture(p, data) {
  const search = h("input", { type: "search", placeholder: "Filter files and symbols", "aria-label": "Filter symbols" });
  const list = h("div");
  const impact = h("div", { "aria-live": "polite" });
  const show = (file) => action("Impact", async () => {
    const found = await api(`/api/impact?id=${p.id}&file=${encodeURIComponent(file)}`);
    impact.replaceChildren(panel(`Impact of changing ${file}`, found.hits.length
      ? rows(found.hits.map((x) => h("li", {}, h("span", { class: "grow mono" }, x.file), h("span", { class: "small muted" }, x.depth === 1 ? "imports it" : `${x.depth} steps away`))))
      : h("p", { class: "muted" }, "No importer found."), h("p", { class: "small muted" }, "From static imports in Python, JavaScript and TypeScript. Dynamic loading and other languages are not seen.")));
    impact.scrollIntoView({ block: "nearest" });
  }, { class: "quiet" });
  const draw = () => {
    const q = search.value.toLowerCase();
    const found = Object.entries(data.symbols).filter(([file, names]) => `${file} ${names.join(" ")}`.toLowerCase().includes(q)).slice(0, 100);
    list.replaceChildren(found.length ? table(["File", "Symbols", ""], found.map(([file, names]) => h("tr", {}, h("td", { class: "mono" }, file),
      h("td", { class: "small" }, names.slice(0, 20).join(", ") + (names.length > 20 ? ` and ${names.length - 20} more` : "")),
      h("td", {}, /\.(py|jsx?|mjs|tsx?)$/.test(file) ? show(file) : null)))) : h("p", { class: "muted" }, "No indexed file matches."));
  };
  search.addEventListener("input", draw);
  draw();
  return [section("Folders", table(["Folder", "Watched files"], Object.entries(data.modules).map(([name, n]) => h("tr", {}, h("td", { class: "mono" }, name), h("td", {}, String(n)))))),
    impact, section("Indexed files and symbols", search, list)];
}

async function project(app, [id, tab = ""]) {
  const found = app.meta.projects.find((p) => p.id === id);
  if (!found || found.state !== "ok") return empty("Project not available", h("p", {}, found?.error || "It is not on the list of projects."), h("a", { href: "#/projects" }, "All projects"));
  if (app.project?.id !== id) { app.select(id); document.querySelector("#topbar select").value = id; }
  const data = await api(`/api/project?id=${id}`);
  const p = data.summary;
  const bodies = {
    "": () => [meta([["Folder", p.path], ["Languages", p.technologies.join(", ") || "none detected"], ["Watched files", String(p.files)],
      ["Current handoff", p.handoff ? "written" : "none yet"], ["Next", p.next_task || noNext(p)]]),
    h("div", { class: "stats" }, [[p.open_tasks, "open tasks"], [p.facts, "facts"], [p.to_check, "marked stale"], [p.decisions, "current decisions"]]
      .map(([v, t]) => h("div", { class: "stat" }, h("b", {}, String(v)), h("span", { class: "small muted" }, t)))),
    checks(p),
    panel("Update memory", h("p", { class: "small muted" }, "Records what changed since the last update and marks the facts it puts in doubt, like relay update."),
      h("div", { class: "row" }, button(app, "Update now", async () => {
        const r = await app.act("update");
        toast(`${r.added.length} added, ${r.changed.length} changed, ${r.deleted.length} deleted, ${r.doubted.length} facts to check`);
        await app.refresh();
      }) || h("span", { class: "muted" }, "Read-only mode")))],
    architecture: () => architecture(p, data),
    activity: () => timelineList(app, id),
    memory: () => [h("div", { class: "row" }, addFact(app)), memoryList(app, data, "facts")],
    tasks: () => [h("div", { class: "row" }, addTask(app)), memoryList(app, data, "tasks")],
    decisions: () => [h("div", { class: "row" }, addDecision(app)), memoryList(app, data, "decisions")],
    handoff: () => [data.handoff ? handoffPreview(data.handoff) : h("p", { class: "muted" }, "No handoff yet."), h("div", { class: "row" }, h("a", { class: "btn", href: "#/handoffs" }, "Open the Handoff Center"))],
    configuration: () => [h("p", { class: "muted" }, "Shown here; changed from the command line or in .relay/config.toml."),
      meta([["Project folder", p.path], ["Dashboard", app.meta.readonly ? "read-only" : "can change memory"],
        ["Autopilot", data.autopilot.status.running ? "running" : "stopped"], ["Updates made by autopilot", String(data.autopilot.status.batches || 0)],
        ...Object.entries(data.autopilot.config).map(([k, v]) => [`autopilot.${k}`, JSON.stringify(v)])])],
  };
  const key = bodies[tab] ? tab : "";
  return [head(p.name, p.description),
    h("nav", { class: "tabs", "aria-label": "Project" }, PROJECT_TABS.map(([v, t]) => h("a", { href: `#/project/${id}${v ? `/${v}` : ""}`, "aria-current": v === key ? "page" : null }, t))),
    await bodies[key]()];
}


// ----- inbox -----
async function inbox(app) {
  if (!app.meta.projects.length) return noProjects();
  const showAll = app.filter.inboxAll === true;
  const scan = app.filter.inboxScan === true;
  app.filter.inboxScan = false;
  const items = await api(`/api/inbox?${showAll ? "all=1&" : ""}${scan ? "scan=1" : ""}`);
  const kinds = [...new Set(items.map((i) => i.kind))];
  const kind = h("select", { "aria-label": "Kind" }, h("option", { value: "" }, "Every kind"), kinds.map((k) => h("option", { value: k }, k)));
  const project = h("select", { "aria-label": "Project" }, h("option", { value: "" }, "All projects"),
    app.meta.projects.filter((p) => p.state === "ok").map((p) => h("option", { value: p.id }, p.name)));
  const list = h("div");
  const dismiss = (item) => button(app, item.dismissed ? "Restore" : "Dismiss", async () => {
    if (item.dismissed || await ask(`Dismiss “${item.title}”?`, { text: "It is hidden from the inbox while this reason stays the same. Nothing is deleted: the item stays in memory, and it comes back if the reason changes. Show dismissed brings it back now.", ok: "Dismiss" })) {
      await change(app, item.dismissed ? "inbox_restore" : "inbox_dismiss", { key: item.key }, item.dismissed ? "Restored" : "Dismissed", item.project);
    }
  }, { class: "quiet" });
  const draw = () => {
    const found = items.filter((i) => (!kind.value || i.kind === kind.value) && (!project.value || i.project === project.value));
    list.replaceChildren(rows(found.map((item) => h("li", {},
      h("div", { class: "grow" }, h("div", {}, chip(KIND[item.kind] || item.kind, item.dismissed ? "" : "warn"), " ", item.title, item.dismissed ? [" ", chip("dismissed")] : null),
        h("div", { class: "small muted" }, `${item.project_name} · ${item.ref} · why: ${item.why}`)),
      h("div", { class: "row" },
        ["fact", "unverified"].includes(item.kind) ? button(app, "Confirm", () => change(app, "fact_confirm", { fact: item.ref }, `${item.ref} confirmed`, item.project), { title: "I checked it: it is still true" }) : null,
        item.kind === "handoff" ? h("a", { class: "btn quiet", href: "#/handoffs", onclick: () => app.select(item.project) }, "Review") : null,
        item.kind === "task" && item.why.startsWith("blocked") ? h("a", { class: "btn quiet", href: "#/tasks", onclick: () => { app.filter.tasks = item.ref; } }, "Resolve") : null,
        h("button", { class: "btn quiet", onclick: () => review(app, item.project, item.ref) }, "Review"),
        h("a", { class: "btn quiet", href: `#/project/${item.project}`, onclick: () => app.select(item.project) }, "Open project"),
        dismiss(item))))));
    if (!found.length) list.append(h("p", { class: "muted" }, items.length ? "Nothing matches." : "Nothing needs your attention."));
  };
  kind.addEventListener("input", draw);
  project.addEventListener("input", draw);
  draw();
  const toggle = h("button", { class: "btn", "aria-pressed": String(showAll), onclick: () => { app.filter.inboxAll = !showAll; app.go("#/inbox"); } }, "Show dismissed");
  const scanner = h("button", { class: "btn", onclick: () => { app.filter.inboxScan = true; app.go("#/inbox"); } }, "Scan docs for drift");
  return [head(`Needs attention (${items.filter((i) => !i.dismissed).length})`, "Facts that changed or nobody has checked yet, decisions whose code changed, conflicts, blocked or unchecked tasks, failed automatic updates, received handoffs and integration problems. Each says why.", scanner, toggle),
    h("div", { class: "row" }, kind, project), list,
    h("p", { class: "small muted" }, scan ? "Documentation drift was scanned for this view." : "Documentation drift needs a full scan, so it is not computed on page load: use Scan docs for drift.")];
}

// ----- tasks and decisions across projects -----
async function everyProject(app) {
  const ready = app.meta.projects.filter((p) => p.state === "ok");
  return Promise.all(ready.map(async (p) => ({ p, data: await api(`/api/project?id=${p.id}`) })));
}

async function tasks(app) {
  if (!app.meta.projects.length) return noProjects();
  const all = (await everyProject(app)).flatMap(({ p, data }) => data.tasks.map((t) => ({ p, t })));
  const state = h("select", { "aria-label": "State" }, [["open", "Open and blocked"], ["blocked", "Blocked"], ["unverified", "Done, not verified"], ["closed", "Closed"], ["", "All"]].map(([v, l]) => h("option", { value: v }, l)));
  const search = h("input", { type: "search", placeholder: "Filter by title, file or id", "aria-label": "Filter tasks", value: app.filter.tasks || "" });
  const list = h("div");
  const test = { open: (t) => !t.done, blocked: (t) => t.state === "blocked" && !t.done, unverified: (t) => t.state === "done" && !t.tested, closed: (t) => t.done, "": () => true };
  const draw = () => {
    app.filter.tasks = search.value;
    const q = search.value.toLowerCase();
    const found = all.filter(({ t }) => test[state.value](t) && `${t.title} ${t.files.join(" ")} ${t.id}`.toLowerCase().includes(q))
      .sort((a, b) => Number(a.t.done) - Number(b.t.done) || PRIORITY[a.t.priority] - PRIORITY[b.t.priority]);
    list.replaceChildren(...found.map(({ p, t }, i) => h("div", { onfocusin: () => app.select(p.id), onclick: () => app.select(p.id) },
      newProject(found, i) ? h("div", { class: "small muted" }, p.name) : null, taskRow(app, t))));
    if (!found.length) list.append(h("p", { class: "muted" }, all.length ? "No task matches." : "No task recorded yet."));
  };
  state.addEventListener("input", draw);
  search.addEventListener("input", draw);
  draw();
  return [head("Tasks", "Every project's tasks. Adding one goes to the current project.", app.project ? addTask(app) : null), h("div", { class: "row" }, state, search), list];
}

// In a list across projects, name the project only where it changes from the row above.
const newProject = (rows, i) => i === 0 || rows[i - 1].p.id !== rows[i].p.id;

async function decisions(app) {
  if (!app.meta.projects.length) return noProjects();
  const all = (await everyProject(app)).flatMap(({ p, data }) => data.decisions.map((d) => ({ p, d })));
  const current = h("select", { "aria-label": "Which" }, [["current", "Current decisions"], ["replaced", "Replaced"], ["", "All"]].map(([v, l]) => h("option", { value: v }, l)));
  const search = h("input", { type: "search", placeholder: "Filter by text, file or id", "aria-label": "Filter decisions" });
  const list = h("div");
  const draw = () => {
    const q = search.value.toLowerCase();
    const found = all.filter(({ d }) => (!current.value || (current.value === "current") === !d.superseded_by)
      && `${d.title} ${d.reason} ${d.alternatives.join(" ")} ${d.evidence.map((e) => e.file).join(" ")} ${d.id}`.toLowerCase().includes(q)).reverse();
    list.replaceChildren(...found.map(({ p, d }, i) => h("div", {}, newProject(found, i) ? h("div", { class: "small muted" }, p.name) : null, decisionRow(d))));
    if (!found.length) list.append(h("p", { class: "muted" }, all.length ? "No decision matches." : "No decision recorded yet."));
  };
  current.addEventListener("input", draw);
  search.addEventListener("input", draw);
  draw();
  return [head("Decisions", "What was decided and why, in every project. A decision is replaced, never edited.", app.project ? addDecision(app) : null), h("div", { class: "row" }, current, search), list];
}

// ----- lessons, checkpoints and preflight for the current project -----
async function lessons(app) {
  const p = app.project;
  if (!p) return noProjects();
  const data = await api(`/api/project?id=${p.id}`);
  const target = h("input", { type: "text", placeholder: "File or folder, relative to the project", "aria-label": "File or folder to check before changing", value: app.filter.preflight || "" });
  const out = h("div", { class: "preflight", "aria-live": "polite" });
  const run = async () => {
    app.filter.preflight = target.value.trim();
    if (!app.filter.preflight) return;
    out.replaceChildren(h("p", { class: "muted" }, "Reading memory and the import graph"));
    try {
      const r = await api(`/api/preflight?id=${p.id}&target=${encodeURIComponent(app.filter.preflight)}`);
      const part = (title, lines) => h("div", {}, h("h3", {}, title), lines.length ? rows(lines.map((l) => h("li", {}, l))) : h("p", { class: "small muted" }, "none recorded"));
      out.replaceChildren(
        part("Decisions to respect", r.decisions.map((d) => `${d.id} ${decided(d)}`)),
        part("Tried before", r.attempts.map((a) => `${a.id} [${a.outcome}] ${a.approach}${a.lesson ? `: ${a.lesson}` : ""}`)),
        part("Open tasks on it", r.tasks.map((t) => `${t.id} ${t.title}`)),
        part("Evidence to check again", r.stale.map((f) => `${f.id} ${f.statement} (${f.source.file})`)),
        part("Files that import it", r.dependents.length ? r.dependents.map(([f, d]) => `${f} (depth ${d})`) : r.impact_note ? [r.impact_note] : []),
        part("Tests to run", r.tests));
    } catch (error) {
      out.replaceChildren(h("p", { class: "alert", role: "alert" }, error.message));
    }
  };
  target.addEventListener("keydown", (e) => { if (e.key === "Enter") run(); });
  if (app.filter.preflight) run();
  const addAttempt = adder(app, "Record attempt", "attempt_add", "What was tried", [{ name: "approach", label: "Approach" },
    { name: "outcome", label: "Outcome", options: ["failed", "partial", "worked"], value: "failed" }, { name: "lesson", label: "What it taught", required: false },
    { name: "files", label: "Files, separated by commas (optional)", required: false }]);
  const addCheckpoint = adder(app, "Save checkpoint", "checkpoint_add", "Checkpoint", [{ name: "note", label: "Where you are, in one line" }]);
  return [head("Lessons and checkpoints", `${p.name}: what was tried before, where work stood, and what to know before a change.`, addAttempt, addCheckpoint),
    panel("Preflight", h("p", { class: "small muted" }, "Before changing a file: decisions, past failures, open tasks, stale evidence, importers and tests. Same as relay preflight."),
      h("div", { class: "row" }, target, h("button", { class: "btn primary", onclick: run }, "Check")), out),
    section(`Attempts (${data.attempts.length})`, data.attempts.length ? rows([...data.attempts].reverse().map((a) => h("li", {},
      h("div", { class: "grow" }, h("div", {}, chip(a.outcome, a.outcome === "failed" ? "warn" : a.outcome === "worked" ? "ok" : ""), " ", a.approach),
        h("div", { class: "small muted" }, [a.lesson ? `lesson: ${a.lesson}` : "no lesson written", a.files.length ? ` · ${a.files.join(", ")}` : ""])),
      h("time", { class: "small muted", datetime: a.timestamp }, when(a.timestamp))))) : h("p", { class: "muted" }, "Nothing recorded. relay attempt \"what you tried\" --lesson \"...\" adds one.")),
    section(`Checkpoints (${data.checkpoints.length})`, data.checkpoints.length ? rows([...data.checkpoints].reverse().map((c) => h("li", {},
      h("div", { class: "grow" }, c.note, h("div", { class: "small muted" }, `${c.open_tasks} open tasks${c.next_task ? ` · next ${c.next_task}` : ""} · ${c.changed.length} files changed since the previous one`)),
      h("time", { class: "small muted", datetime: c.timestamp }, when(c.timestamp))))) : h("p", { class: "muted" }, "No checkpoint yet. relay checkpoint \"where you are\" saves one.")),
  ];
}

// ----- system: doctor, integrations, autopilot, settings -----
async function system(app) {
  const p = app.project;
  const data = await api(`/api/system${p ? `?id=${p.id}` : ""}`);
  const pr = data.project;
  const bad = data.checks.filter((c) => !c.ok);
  return [
    head("System", `Relay ${data.version}, Python ${data.python}, ${data.platform}. Same checks as relay doctor; this page changes nothing.`),
    panel(bad.length ? `Doctor: ${bad.length} to fix` : "Doctor: all checks pass",
      rows(data.checks.map((c) => h("li", {}, chip(c.ok ? "ok" : "fix", c.ok ? "ok" : "error"), h("span", { class: "grow" }, c.text), c.ok ? null : h("span", { class: "small muted" }, c.fix))))),
    panel("Integrations", table(["Integration", "State", "Note"], data.integrations.map((i) => h("tr", {}, h("td", {}, i.name), h("td", {}, i.state), h("td", { class: "small muted" }, i.note))))),
    pr ? panel(`Autopilot · ${pr.name}`,
      meta([["State", pr.autopilot.running ? "running" : "stopped"], ["Updates", String(pr.autopilot.batches || 0)], ["Handoffs rewritten", String(pr.autopilot.handoffs || 0)],
        ["Last", pr.autopilot.last || ""], ["AI calls, network, tests run", "0, 0, 0: autopilot only rescans files"]]),
      pr.autopilot_config.error ? h("p", { class: "alert" }, pr.autopilot_config.error) : h("pre", {}, JSON.stringify(pr.autopilot_config, null, 2)),
      pr.autopilot_log.length ? [h("h3", {}, "Last updates"), h("pre", {}, pr.autopilot_log.join("\n"))] : h("p", { class: "small muted" }, "No update logged yet."),
      h("p", { class: "small muted" }, "Start or stop it in a terminal: relay autopilot run, relay autopilot install-hooks. The dashboard does not start background processes.")) : null,
    pr ? panel("Settings and storage", meta([["Project", pr.path], ["State size", `${Math.round(pr.state_bytes / 1024)} KB`], ["Relay home", data.home],
      ["Context settings", Object.keys(pr.context).length ? Object.entries(pr.context).map(([k, v]) => `${k}: ${v}`).join(", ") : "none: see What the agent reads"],
      ["Backups", pr.backups.length ? pr.backups.join(", ") : "none: relay backup makes one"], ["Dashboard", data.readonly ? "read-only" : "can change memory"]])) : null,
  ];
}

// ----- companion: the optional 3D desktop mascot -----
async function companion(app) {
  const data = await api("/api/companion");
  const p = app.project;
  const run = (label, name) => h("button", { class: "btn", onclick: async (e) => {
    e.target.disabled = true;
    try {
      await app.act(name);
      await new Promise((done) => setTimeout(done, 900));
      await app.refresh();
    } catch (error) { toast(error.message, true); e.target.disabled = false; }
  } }, label);
  return [
    head("Companion", "The optional 3D mascot that lives on your desktop and reacts to Relay events. Relay works the same without it."),
    panel("App", meta([["State", data.running ? `running (pid ${data.pids.join(", ")})` : "not running"],
        ["App", data.app || "not registered"], ["Settings folder", data.settings_dir]]),
      !data.registered ? h("p", { class: "small muted" }, "Register the app first, in a terminal: relay companion install <path to relay-companion>")
        : !p ? h("p", { class: "small muted" }, "Select a project to start the companion for it.")
        : data.running ? run("Stop companion", "companion_stop") : run(`Start for ${p.name}`, "companion_start"),
      h("p", { class: "small muted" }, "Size, quality, notifications, quiet hours, wandering and startup are in the app: click the mascot, then Impostazioni.")),
    panel("3D viewer", data.viewer
      ? [h("p", {}, "The real GLB model with all its animation clips."), h("a", { class: "btn", href: "/companion-viewer/preview.html", target: "_blank", rel: "noopener" }, "Open the 3D viewer")]
      : h("p", { class: "small muted" }, "Not built. In a source checkout run: npm ci, then npm run build, inside companion-desktop.")),
  ];
}

// ----- insights -----
async function insights(app) {
  if (!app.meta.projects.length) return noProjects();
  const data = await api("/api/insights");
  const pct = (a, b) => (b ? `${Math.round((a / b) * 100)}%` : "n/a");
  const bench = h("div", { "aria-live": "polite" });
  const runBench = app.project ? action(`Measure ${app.project.name}`, async () => {
    const b = await api(`/api/benchmark?id=${app.project.id}`);
    bench.replaceChildren(meta([["Files watched", String(b.files)], ["All watched files", `about ${b.all_files_tokens} tokens`],
      ["handoff.link", `about ${b.handoff_tokens} tokens`], ["Scan time", `${b.scan_seconds} s`],
      ["Largest files", (b.largest || []).map(([f, t]) => `${f} (${t})`).join(", ")]]),
      h("p", { class: "small muted" }, "Rough sizes of text (characters / 4), not a measured session or a provider's token count. Same as relay benchmark --full."));
  }) : null;
  return [head("Insights", "Counts from stored memory, per project. Nothing here is estimated or scored.", runBench), bench,
    h("div", { class: "scroll" }, table(["Project", "Facts checked", "With a source", "To recheck", "Tasks open (blocked)", "Done with a check", "Median open-task age", "Decisions (replaced)", "Attempts failed / partial / worked", "Checkpoints", "Handoffs"],
      data.map((r) => h("tr", {},
        h("td", {}, r.name),
        h("td", {}, `${r.facts.verified + r.facts.user_confirmed} of ${r.facts_total}`),
        h("td", {}, `${r.facts_with_source} of ${r.facts_total}`),
        h("td", {}, String(r.facts.stale + r.facts.invalidated)),
        h("td", {}, `${r.tasks_open} (${r.tasks_blocked})`),
        h("td", {}, `${r.tasks_done_verified} of ${r.tasks_done} (${pct(r.tasks_done_verified, r.tasks_done)})`),
        h("td", {}, r.open_task_age_median_days === null ? "no open task" : `${r.open_task_age_median_days} days`),
        h("td", {}, `${r.decisions_current} (${r.decisions_replaced})`),
        h("td", {}, `${r.attempts.failed} / ${r.attempts.partial} / ${r.attempts.worked}`),
        h("td", {}, String(r.checkpoints)), h("td", {}, String(r.handoffs))))))];
}

// ----- mesh -----
function meshGraph(m) {
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (text) e.textContent = text; return e; };
  const n = m.projects.length;
  const pos = Object.fromEntries(m.projects.map((p, i) => [p, [200 + 150 * Math.cos((2 * Math.PI * i) / n - Math.PI / 2), 170 + 130 * Math.sin((2 * Math.PI * i) / n - Math.PI / 2)]]));
  const edges = {};
  for (const u of m.uses) edges[`${u.user}>${u.target}`] = (edges[`${u.user}>${u.target}`] || 0) + 1;
  const svg = el("svg", { viewBox: "0 0 400 340", class: "mesh", role: "img", "aria-label": `${n} projects. ` + (Object.entries(edges).map(([k, c]) => `${k.replace(">", " uses ")} (${c} symbols)`).join(". ") || "No project uses another.") });
  const defs = el("defs", {});
  const marker = el("marker", { id: "arrow", viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "6", markerHeight: "6", orient: "auto-start-reverse" });
  marker.append(el("path", { d: "M0 0L10 5L0 10z", class: "mesh-arrow" }));
  defs.append(marker);
  svg.append(defs);
  for (const [key, count] of Object.entries(edges)) {
    const [a, b] = key.split(">");
    const [x1, y1] = pos[a]; const [x2, y2] = pos[b];
    const d = Math.hypot(x2 - x1, y2 - y1) || 1;
    svg.append(el("line", { x1: x1 + ((x2 - x1) / d) * 34, y1: y1 + ((y2 - y1) / d) * 34, x2: x2 - ((x2 - x1) / d) * 38, y2: y2 - ((y2 - y1) / d) * 38, class: "mesh-edge", "marker-end": "url(#arrow)" }));
    svg.append(el("text", { x: (x1 + x2) / 2, y: (y1 + y2) / 2 - 4, class: "mesh-count" }, String(count)));
  }
  for (const p of m.projects) {
    const [x, y] = pos[p];
    svg.append(el("circle", { cx: x, cy: y, r: "32", class: "mesh-node" }), el("text", { x, y: y + 4, class: "mesh-label" }, p.length > 12 ? `${p.slice(0, 11)}…` : p));
  }
  return svg;
}

async function mesh(app) {
  const data = await api("/api/mesh");
  if (!data.length) {
    return [head("Mesh", "Impacts across projects that live in one folder."), empty("No mesh found",
      h("p", {}, "A mesh links the projects inside one folder. In the parent folder of your projects, run:"), h("pre", {}, "relay mesh init"),
      h("p", { class: "muted" }, "The dashboard reads the saved baseline in .relay-mesh/mesh.json next to a known project."))];
  }
  return [head("Mesh", "Which project uses which symbols of another, from the saved baseline. relay mesh impact <project> compares with now."),
    data.map((m) => panel(m.root, m.error ? h("p", { class: "alert" }, m.error) : [
      meshGraph(m),
      m.uses.length ? table(["Project", "File and line", "Uses", "From"], m.uses.slice(0, 200).map((u) => h("tr", {}, h("td", {}, u.user), h("td", { class: "mono" }, `${u.file}:${u.line}`),
        h("td", { class: "mono" }, u.symbol), h("td", {}, `${u.target} · ${u.target_file}`)))) : h("p", { class: "muted" }, "No project uses another."),
      h("p", { class: "small muted" }, `Signatures saved: ${Object.entries(m.signatures).map(([p, c]) => `${p} ${c}`).join(", ")}`)]))];
}

// ----- knowledge graph: memory items and the files they point at -----
async function knowledge(app) {
  const p = app.project;
  if (!p) return noProjects();
  const data = await api(`/api/project?id=${p.id}`);
  const items = [
    ...data.facts.filter((f) => !f.retired && f.source).map((f) => ({ id: f.id, kind: "fact", text: f.statement, files: [f.source.file], tone: ["stale", "invalidated"].includes(f.status) ? "warn" : "" })),
    ...data.decisions.filter((d) => !d.superseded_by).map((d) => ({ id: d.id, kind: "decision", text: d.title, files: d.evidence.map((e) => e.file), tone: "" })),
    ...data.tasks.filter((t) => !t.done).map((t) => ({ id: t.id, kind: "task", text: t.title, files: t.files, tone: t.state === "blocked" ? "warn" : "" })),
    ...data.attempts.map((a) => ({ id: a.id, kind: "attempt", text: a.approach, files: a.files, tone: a.outcome === "failed" ? "warn" : "" })),
  ].filter((i) => i.files.length);
  const files = [...new Set(items.flatMap((i) => i.files))].slice(0, 24);
  const kinds = h("select", { "aria-label": "Show" }, [["", "Every kind"], ["fact", "Facts"], ["decision", "Decisions"], ["task", "Open tasks"], ["attempt", "Attempts"]].map(([v, l]) => h("option", { value: v }, l)));
  const holder = h("div");
  const detail = h("div", { "aria-live": "polite", class: "small" }, h("p", { class: "muted" }, "Select a file or an item to see what is linked to it."));
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (text) e.textContent = text; return e; };
  const draw = () => {
    const shown = items.filter((i) => !kinds.value || i.kind === kinds.value).slice(0, 40);
    const H = Math.max(360, Math.max(files.length, shown.length) * 30 + 40);
    const svg = el("svg", { viewBox: `0 0 760 ${H}`, class: "graph", role: "img", "aria-label": `${shown.length} memory items linked to ${files.length} files. The list below the graph has the same links.` });
    const fy = (f) => 30 + files.indexOf(f) * ((H - 60) / Math.max(1, files.length - 1 || 1));
    const iy = (n) => 30 + n * ((H - 60) / Math.max(1, shown.length - 1 || 1));
    const focus = (label, linked) => detail.replaceChildren(h("h3", {}, label), linked.length ? rows(linked.map((x) => h("li", {}, x))) : h("p", { class: "muted" }, "Nothing linked."));
    shown.forEach((it, n) => it.files.filter((f) => files.includes(f)).forEach((f) => svg.append(el("path", { d: `M200 ${iy(n)} C 380 ${iy(n)}, 380 ${fy(f)}, 560 ${fy(f)}`, class: `graph-edge k-${it.kind}`, "data-file": f, "data-item": it.id }))));
    shown.forEach((it, n) => {
      const g = el("g", { class: `graph-item k-${it.kind}`, tabindex: "0", role: "button", "aria-label": `${it.kind} ${it.id}: ${it.text}` });
      g.append(el("circle", { cx: 200, cy: iy(n), r: 6 }), el("text", { x: 190, y: iy(n) + 4, "text-anchor": "end" }, `${it.id} ${it.text.length > 26 ? `${it.text.slice(0, 25)}…` : it.text}`));
      const show = () => { svg.querySelectorAll(".graph-edge").forEach((e) => e.classList.toggle("on", e.dataset.item === it.id)); focus(`${it.kind} ${it.id}: ${it.text}`, it.files.map((f) => `file ${f}`)); };
      g.addEventListener("click", show); g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(); } });
      svg.append(g);
    });
    files.forEach((f) => {
      const g = el("g", { class: "graph-file", tabindex: "0", role: "button", "aria-label": `file ${f}` });
      g.append(el("rect", { x: 560, y: fy(f) - 11, width: 190, height: 22, rx: 5 }), el("text", { x: 568, y: fy(f) + 4 }, f.length > 26 ? `…${f.slice(-25)}` : f));
      const show = () => { svg.querySelectorAll(".graph-edge").forEach((e) => e.classList.toggle("on", e.dataset.file === f)); focus(f, items.filter((i) => i.files.includes(f)).map((i) => `${i.kind} ${i.id}: ${i.text}`)); };
      g.addEventListener("click", show); g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(); } });
      svg.append(g);
    });
    holder.replaceChildren(shown.length ? svg : h("p", { class: "muted" }, "No item of this kind points at a file."));
  };
  kinds.addEventListener("input", draw);
  draw();
  return [head("Knowledge graph", `${p.name}: facts, current decisions, open tasks and attempts, linked to the files they point at. Items without a file are not drawn.`),
    h("div", { class: "row" }, kinds), h("div", { class: "split" }, h("section", { class: "panel" }, holder), h("section", { class: "panel" }, h("h2", {}, "Linked"), detail)),
    items.length ? null : h("p", { class: "muted" }, "Nothing to draw yet: add facts with --file, decisions with --at, tasks with --file.")];
}

// ----- replay: step through what Relay recorded, oldest first -----
async function replay(app) {
  const p = app.project;
  if (!p) return noProjects();
  const events = (await api("/api/timeline")).filter((r) => r.project === p.id).reverse();
  if (!events.length) return [head("Replay", "Nothing recorded yet.")];
  const slider = h("input", { type: "range", min: "1", max: String(events.length), value: String(events.length), "aria-label": "Event number" });
  const view = h("div", { "aria-live": "polite" });
  let timer = null;
  const draw = () => {
    const n = Number(slider.value);
    const seen = events.slice(0, n);
    const count = {};
    for (const e of seen) count[e.category] = (count[e.category] || 0) + 1;
    const e = events[n - 1];
    view.replaceChildren(
      h("p", {}, chip(`${n} of ${events.length}`), " ", h("time", { datetime: e.time }, when(e.time))),
      h("h3", {}, e.text), e.files.length ? h("p", { class: "mono small" }, e.files.slice(0, 30).join(", ")) : null,
      h("p", { class: "small muted" }, "Up to this point: " + Object.entries(count).map(([k, v]) => `${v} ${LABELS[k] || k}`).join(", ")));
  };
  const play = h("button", { class: "btn", onclick: () => {
    if (timer) { clearInterval(timer); timer = null; play.textContent = "Play"; return; }
    if (Number(slider.value) >= events.length) slider.value = "1";
    play.textContent = "Pause";
    timer = setInterval(() => { if (Number(slider.value) >= events.length || !document.contains(slider)) { clearInterval(timer); timer = null; play.textContent = "Play"; return; } slider.value = String(Number(slider.value) + 1); draw(); }, 900);
  } }, "Play");
  slider.addEventListener("input", draw);
  draw();
  return [head("Replay", `${p.name}: Relay's recorded history, one event at a time. It replays the record, not the code.`), h("div", { class: "row" }, play, slider), panel("Event", view)];
}

// ----- session radar: who is working on what, from .relay/coord.db -----
const STATUS_TONE = { active: "ok", waiting_for_approval: "warn", stale: "warn", unknown: "warn", completed: "", stopped: "", idle: "", paused: "", starting: "" };
const ago = (iso) => {
  const s = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
  return s < 90 ? `${s} seconds ago` : s < 5400 ? `${Math.round(s / 60)} minutes ago` : s < 172800 ? `${Math.round(s / 3600)} hours ago` : `${Math.round(s / 86400)} days ago`;
};

async function sessions(app) {
  const p = app.project;
  if (!p) return noProjects();
  const r = await api(`/api/radar?id=${p.id}`);
  const intro = head("Sessions", `${p.name}: agent and human sessions, what they declared, what they claimed, and where they overlap. Status comes only from reported events; silence is shown as stale or unknown.`);
  if (!r.available) {
    return [intro, empty("No session has registered",
      h("p", {}, "Sessions appear when an agent's hooks register them (Claude Code, with the Relay plugin) or when someone runs:"),
      h("pre", {}, "relay session start --provider claude-code --task \"...\" --scope src/auth/**"),
      h("p", { class: "muted" }, "Nothing here is sample data. relay demo coordination builds a separate synthetic project to try it."))];
  }
  const live = r.sessions.filter((s) => !["completed", "stopped", "unknown"].includes(s.observed_status));
  const claimsOf = (id) => r.claims.filter((c) => c.session_id === id);
  const card = (s) => h("li", { class: "session" },
    h("div", { class: "grow" },
      h("div", {}, h("strong", {}, s.provider), s.simulated ? [" ", chip("simulated", "warn")] : null, " ", h("span", { class: "mono small" }, s.session_id), " ",
        chip(s.observed_status.replaceAll("_", " "), STATUS_TONE[s.observed_status] ?? "")),
      h("div", {}, s.current_task || h("span", { class: "muted" }, "no task declared")),
      h("div", { class: "small muted" }, [
        `branch ${s.git_branch || "unknown"}`,
        s.worktree === r.worktree ? " · this checkout" : ` · worktree ${s.worktree}`,
        ` · scope ${s.declared_scope.join(", ") || "not declared"}`,
        ` · status from ${s.status_source.replaceAll("_", " ")}`,
        ["stale", "unknown"].includes(s.observed_status) ? ` (last reported: ${s.status.replaceAll("_", " ")})` : "",
        ` · last seen ${ago(s.last_seen_at)}`]),
      claimsOf(s.session_id).length ? rows(claimsOf(s.session_id).map((c) => h("li", { class: "small" },
        h("span", { class: "mono" }, `${c.claim_id} ${c.type} ${c.resource}`), c.reason ? ` · ${c.reason}` : "", ` · until ${when(c.expires_at)}`, " ",
        button(app, "Release", () => {
          if (!confirm(`Release ${c.claim_id} held by ${c.session_id}? It is logged as an override.`)) return;
          return change(app, "claim_release", { claim: c.claim_id }, `${c.claim_id} released`);
        }, { class: "btn" })))) : null),
    ["completed", "stopped"].includes(s.status) ? null : button(app, "Mark ended", () => {
      if (!confirm(`Mark ${s.session_id} as ended? Use this only when you know it is no longer running; its claims are released.`)) return;
      return change(app, "session_mark_ended", { session: s.session_id }, `${s.session_id} marked ended`);
    }, { class: "btn" }));
  const conflict = (c) => h("li", {},
    h("div", { class: "grow" },
      h("div", {}, chip(c.severity, c.severity === "high" ? "error" : "warn"), " ", c.explanation, h("span", { class: "small muted" }, ` · confidence ${c.confidence}`)),
      h("div", { class: "small muted" }, `${c.sessions.join(" and ")}${c.same_worktree ? "" : " · separate worktrees"}`),
      rows(c.evidence.map((e) => h("li", { class: "small mono" }, e))),
      h("div", { class: "small" }, `Suggestion: ${c.suggestion}`)),
    button(app, "Mark handled", async () => {
      const got = await ask("Mark conflict as handled", { fields: [{ name: "note", label: "How it was handled", required: false }], ok: "Mark handled" });
      if (got) return change(app, "conflict_resolve", { conflict: c.conflict_id, note: got.note || "handled in the dashboard" }, "Conflict marked as handled");
    }, { class: "btn" }));
  return [intro,
    h("p", { class: "small muted" }, `Policy: ${r.settings.policy} · stale after ${r.settings.stale_minutes} minutes · unknown after ${r.settings.expire_hours} hours. relay coordination policy review changes it.`),
    section(`Conflicts (${r.conflicts.length})`, r.conflicts.length ? rows(r.conflicts.map(conflict)) : h("p", { class: "muted" }, "No overlap between live sessions.")),
    section(`Live sessions (${live.length})`, live.length ? rows(live.map(card)) : h("p", { class: "muted" }, "No live session.")),
    r.sessions.length > live.length ? section(`Ended or silent (${r.sessions.length - live.length})`, rows(r.sessions.filter((s) => !live.includes(s)).map(card))) : null,
    section("Coordination log", r.events.length ? table(["#", "When", "Event", "Session", "Details"], r.events.slice(0, 40).map((e) => h("tr", {},
      h("td", {}, String(e.seq)), h("td", {}, when(e.timestamp)), h("td", { class: "mono" }, e.type), h("td", { class: "mono" }, e.session_id || "-"),
      h("td", { class: "small" }, JSON.stringify(e.payload).slice(0, 160))))) : h("p", { class: "muted" }, "No events.")),
  ];
}

// ----- guide: the whole skill, step by step; progress from the current project's stored state -----
function copyable(command) {
  const copy = h("button", { class: "btn", "aria-label": `Copy: ${command}` }, "Copy");
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(command.replace(/\s+#.*$/, ""));
      toast("Copied");
    } catch {
      toast("Copy is not allowed here: select the text instead", true);
    }
  });
  return h("div", { class: "row command" }, h("pre", { class: "grow" }, command), copy);
}

async function guide(app) {
  const p = app.project;
  const r = await api(`/api/guide${p ? `?id=${p.id}` : ""}`);
  const counted = r.steps.filter((s) => s.check && r.progress[s.check]);
  const done = counted.filter((s) => r.progress[s.check].done).length;
  const anchors = {};
  const toc = h("ol", { class: "toc" }, r.steps.map((s) => h("li", {},
    h("button", { class: "linklike", onclick: () => anchors[s.id]?.scrollIntoView({ behavior: "smooth", block: "start" }) }, s.title),
    s.check && r.progress[s.check] ? [" ", chip(r.progress[s.check].done ? "done" : "not yet", r.progress[s.check].done ? "ok" : "")] : null)));
  const chapter = (s, i) => {
    const state = s.check ? r.progress[s.check] : null;
    const node = h("section", { class: "panel guide-step", id: `guide-${s.id}`, tabindex: "-1" },
      h("h2", {}, `${i + 1}. ${s.title} `, state ? chip(state.done ? "done in this project" : "not yet in this project", state.done ? "ok" : "") : null),
      h("p", {}, s.why),
      state ? h("p", { class: "small muted" }, state.detail) : null,
      s.say.length ? [h("h3", {}, "Say or type to your agent"), rows(s.say.map((x) => h("li", { class: "mono" }, x)))] : null,
      s.run.length ? [h("h3", {}, s.terminal ? "Type in a terminal" : "What it runs (you can type these too)"), s.run.map(copyable)] : null,
      h("h3", {}, "What you will see"), h("p", {}, s.see),
      s.links.length ? h("p", { class: "small" }, "In the dashboard: ", s.links.map(([route, label], k) => [k ? " · " : "", h("a", { href: `#/${route}` }, label)])) : null,
      s.skill ? h("p", { class: "small muted" }, `Skill section: ${s.skill}`) : null);
    anchors[s.id] = node;
    return node;
  };
  return [head("Guide", `Everything the Relay skill does, in order. Relay ${r.version}. The page runs nothing: it shows what to say to your agent or type in a terminal.`),
    p ? h("p", {}, `Progress in ${r.project || p.name}, read from its stored state: `, h("strong", {}, `${done} of ${counted.length}`), " steps done.")
      : h("p", { class: "muted" }, "No project yet: progress appears once a project is initialized with relay init."),
    panel("Contents", toc),
    r.steps.map(chapter),
    h("p", { class: "small muted" }, "Full command list: docs/CLI_REFERENCE.md. Installation problems: docs/INSTALLATION.md.")];
}

// ----- work packages between AI tools (relay work) -----
const WORK_STATES = [["incoming", "Incoming"], ["ready", "Ready"], ["in_progress", "In progress"], ["blocked", "Blocked"],
  ["review_needed", "Review needed"], ["completed", "Completed"], ["failed", "Failed"]];
async function work(app) {
  const { packages, summary } = await api("/api/work");
  const state = app.filter.work || "";
  const act = (name, args, message) => change(app, name, args, message, ""); // work packages belong to no single project
  const tabs = h("div", { class: "row" }, [["", `All (${packages.length})`], ...WORK_STATES.map(([k, l]) => [k, `${l} (${summary.counts[k] || 0})`])]
    .map(([k, l]) => h("button", { class: "btn quiet", "aria-pressed": String(state === k), onclick: () => { app.filter.work = k; app.go("#/work"); } }, l)));
  const shown = packages.filter((p) => !state || p.status === state);
  const list = rows(shown.map((p) => h("li", {},
    h("div", { class: "grow" },
      h("div", {}, chip(WORK_STATES.find(([k]) => k === p.status)?.[1] || p.status, ["blocked", "review_needed", "failed"].includes(p.status) ? "warn" : ""), " ",
        h("code", {}, p.id), " ", p.title),
      h("div", { class: "small muted" }, [p.source, " → ", p.to || "not chosen", p.project ? ` · ${p.project}` : "", ` · ${p.type}`,
        p.results ? ` · ${p.results} result${p.results > 1 ? "s" : ""}` : "", ` · ${p.age}`].join(""))),
    h("div", { class: "row" },
      p.status === "incoming" ? button(app, "Approve", () => act("work_approve", { package: p.id }, `${p.id} is ready`), { title: "I read it: an agent may work on it" }) : null,
      p.status === "review_needed" ? button(app, "Accept", () => act("work_accept", { package: p.id }, `${p.id} completed`), { title: "I checked the result" }) : null,
      p.status === "review_needed" ? button(app, "Rework", async () => {
        const corrections = prompt(`What needs to change in ${p.id}?`);
        if (corrections) await act("work_rework", { package: p.id, corrections }, `${p.id} sent back`);
      }, { class: "quiet" }) : null,
      ["completed", "failed"].includes(p.status) ? button(app, "Archive", () => act("work_archive", { package: p.id }, `${p.id} archived`), { class: "quiet" }) : null,
      h("button", { class: "btn quiet", onclick: () => navigator.clipboard?.writeText(`relay work show ${p.id}`).then(() => toast("Copied")) , title: "Copy the command that shows the whole package" }, "Copy command")))));
  return [head(`Work between AI tools (${summary.needs_attention} need you)`,
    "Work packages captured from ChatGPT, Claude, Codex, the browser extension or the command line. An agent can start one only after a person approves it, and only a person accepts its result. Details: relay work show <id>.", tabs),
    shown.length ? list : empty("No work packages here", h("p", {}, "Create one from a terminal:"),
      h("pre", {}, 'relay work create "Add CSV export" --goal "..." --to claude_code'),
      h("p", { class: "muted" }, "or with the Send to Relay browser extension. Nothing here is sample data."))];
}

export const VIEWS = { overview, inbox, work, projects, project, sessions, guide, memory, tasks, decisions, lessons, insights, mesh, knowledge, replay, timeline, handoffs, context, system, companion };
