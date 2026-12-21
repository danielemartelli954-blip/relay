// Shell and routing: sidebar, top bar, theme, project selection, command palette.
import { api, h, icon, toast, empty } from "./ui.js";
import { VIEWS } from "./views.js";

// The three everyday actions first (resume, tasks, hand over) and the memory they rest on. Every other page is
// still here, under More, with a name that says what it shows.
const NAV = [
  [null, [["overview", "Where things stand"], ["tasks", "Tasks"], ["handoffs", "Hand over"], ["memory", "Memory"]]],
  ["All projects", [["projects", "Projects"], ["inbox", "Needs attention"], ["work", "Work between tools"]]],
  ["More", [["timeline", "Activity"], ["decisions", "Decisions"], ["lessons", "Lessons and saves"], ["context", "What the agent reads"],
    ["sessions", "Live sessions"], ["replay", "Replay"], ["knowledge", "Knowledge graph"], ["mesh", "Mesh"], ["insights", "Insights"], ["companion", "Companion"]]],
  ["Help", [["guide", "Guide"], ["system", "System"]]],
];
const FOLDED = new Set(["More"]);

const store = (key, value) => {
  try {
    if (value === undefined) return localStorage.getItem(`relay.${key}`);
    localStorage.setItem(`relay.${key}`, value);
  } catch { /* private window: preferences are not kept */ }
  return value;
};

export const app = {
  meta: null,
  filter: {},
  get project() {
    const ready = (this.meta?.projects || []).filter((p) => p.state === "ok");
    // A link may name the project by id (#/memory?project=abc123); it becomes the current one.
    const linked = new URLSearchParams(location.hash.split("?")[1] || "").get("project");
    if (linked && ready.some((p) => p.id === linked)) store("project", linked);
    // Otherwise the project the dashboard was started in, then the one with the newest activity.
    const newest = [...ready].sort((a, b) => (b.last_event?.time || "").localeCompare(a.last_event?.time || ""))[0];
    return ready.find((p) => p.id === store("project")) || ready.find((p) => p.id === this.meta?.started_in)
      || newest || null;
  },
  select(id) { store("project", id); },
  go(hash) { if (location.hash === hash) render(); else location.hash = hash; },
  async refresh() { this.meta = await api("/api/meta"); await render(); },
  act(action, args = {}, project = this.project?.id) { return api("/api/action", { project, action, args }); },
};

const root = document.getElementById("app");
const media = matchMedia("(prefers-color-scheme: dark)");

function applyTheme() {
  // The address may force a theme (?theme=dark in the fragment); otherwise the saved choice, else the system.
  const forced = new URLSearchParams(location.hash.split("?")[1] || "").get("theme");
  const choice = forced || store("theme") || "system";
  document.documentElement.dataset.theme = choice === "system" ? (media.matches ? "dark" : "light") : choice;
}
media.addEventListener("change", applyTheme);

function route() {
  const [path] = location.hash.replace(/^#\//, "").split("?");
  const [name, ...rest] = path.split("/");
  return { name: VIEWS[name] ? name : "overview", params: rest };
}

function shell() {
  const current = route().name === "project" ? "projects" : route().name;
  document.getElementById("sidebar").replaceChildren(
    h("div", { class: "brand" }, icon("relay"), h("span", {}, "Relay")),
    h("nav", { "aria-label": "Main" }, NAV.map(([group, items]) => {
      const links = items.map(([id, label]) => h("a", {
        class: "nav", href: `#/${id}`, title: label, "aria-label": label, "aria-current": current === id ? "page" : null,
        onclick: () => root.classList.remove("drawer"),
      }, icon(id), h("span", {}, label)));
      if (!FOLDED.has(group)) return [group ? h("div", { class: "group" }, group) : null, links];
      const open = items.some(([id]) => id === current);
      return h("details", { class: "fold", open: open || null }, h("summary", { class: "group" }, group), links);
    })),
    h("div", { class: "foot small muted", title: app.meta?.readonly ? "Started with relay dashboard --readonly: pages show everything, buttons that change memory are hidden." : "Runs on this computer only (127.0.0.1)." },
      `Relay ${app.meta?.version || ""} · this computer only`, app.meta?.readonly ? " · view only (--readonly)" : ""),
  );

  const ready = (app.meta?.projects || []).filter((p) => p.state === "ok");
  const select = ready.length ? h("select", {
    "aria-label": "Current project", value: app.project.id,
    onchange: (e) => {
      app.select(e.target.value);
      if (route().name === "project") app.go(`#/project/${e.target.value}`); else render();
    },
  }, ready.map((p) => h("option", { value: p.id }, p.name))) : null;
  const theme = h("select", {
    "aria-label": "Theme", value: new URLSearchParams(location.hash.split("?")[1] || "").get("theme") || store("theme") || "system",
    onchange: (e) => { store("theme", e.target.value); applyTheme(); },
  }, [["system", "System theme"], ["light", "Light"], ["dark", "Dark"]].map(([v, t]) => h("option", { value: v }, t)));

  document.getElementById("topbar").replaceChildren(
    h("button", { class: "btn quiet menu-button", "aria-label": "Open menu", onclick: () => root.classList.toggle("drawer") }, icon("menu")),
    h("button", {
      class: "btn quiet collapse-button", "aria-label": "Collapse or expand the sidebar",
      onclick: () => store("collapsed", root.classList.toggle("collapsed") ? "1" : "0"),
    }, icon("collapse")),
    select || h("span", { class: "muted" }, "No project yet"),
    h("span", { class: "grow" }),
    h("button", { class: "btn", "aria-label": "Search (Ctrl+K)", onclick: palette }, icon("search"), h("span", { class: "wide" }, "Search"), h("kbd", { class: "small muted wide" }, "Ctrl K")),
    theme,
  );
}

let turn = 0;
async function render() {
  const mine = ++turn;
  const { name, params } = route();
  const main = document.getElementById("main");
  applyTheme();
  shell();
  main.replaceChildren(h("div", { class: "empty" }, h("div", { class: "spinner" }), h("p", { class: "muted" }, "Loading")));
  try {
    const view = await VIEWS[name](app, params);
    if (mine !== turn) return; // a newer navigation finished first
    main.replaceChildren(h("div", { class: "view" }, view));
  } catch (error) {
    if (mine !== turn) return;
    main.replaceChildren(h("div", { class: "alert", role: "alert" }, h("h2", {}, "This page could not be shown"), h("p", {}, error.message),
      h("button", { class: "btn", onclick: render }, "Try again")));
  }
}

function palette() {
  if (document.querySelector("dialog.palette")) return;
  const project = app.project;
  const commands = [
    ["Resume: see what the next session receives", "#/context"],
    ["Create a handoff", "#/handoffs"],
    ["Open project memory", "#/memory"],
    ["Check sources and documentation", project ? `#/project/${project.id}` : "#/projects"],
    ["All projects", "#/projects"],
    ["Activity timeline", "#/timeline"],
  ];
  let rows = [], selected = 0, timer = 0, asked = 0;
  const list = h("ul", { class: "results", role: "listbox", id: "results" });
  const input = h("input", { type: "search", placeholder: "Search facts, decisions, tasks, events, symbols", "aria-label": "Search", "aria-controls": "results" });
  const dialog = h("dialog", { class: "palette", "aria-label": "Search" }, input, list);

  const open = (row) => {
    dialog.close();
    if (!row.project) return app.go(row.hash);
    app.select(row.project);
    if (row.kind === "event") return app.go("#/timeline");
    if (row.kind === "symbol") return app.go(`#/project/${row.project}/architecture`);
    app.filter.memory = row.ref;
    app.filter.tab = "all";
    app.go("#/memory");
  };
  const draw = () => {
    list.replaceChildren(...rows.map((row, i) => h("li", { role: "option", "aria-selected": String(i === selected), onclick: () => open(row) },
      h("span", { class: "grow" }, row.text), h("span", { class: "small muted" }, row.project ? `${row.kind} · ${row.project_name}` : "go to"))));
    if (!rows.length) list.append(h("li", { class: "muted" }, "Nothing found"));
    list.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
  };
  const update = () => {
    const query = input.value.trim().toLowerCase();
    const matches = commands.filter(([label]) => label.toLowerCase().includes(query)).map(([text, hash]) => ({ text, hash }));
    rows = matches; selected = 0; draw();
    clearTimeout(timer);
    const mine = ++asked;
    if (query.length < 2) return;
    timer = setTimeout(async () => {
      try {
        const found = await api(`/api/search?q=${encodeURIComponent(query)}`);
        if (mine === asked) { rows = [...found, ...matches]; draw(); }
      } catch (error) { toast(error.message, true); }
    }, 180);
  };
  input.addEventListener("input", update);
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      selected = (selected + (e.key === "ArrowDown" ? 1 : -1) + rows.length) % (rows.length || 1);
      draw();
    } else if (e.key === "Enter" && rows[selected]) { e.preventDefault(); open(rows[selected]); }
  });
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
  update();
}

addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); palette(); }
  if (e.key === "Escape") root.classList.remove("drawer");
});
addEventListener("hashchange", () => render().then(() => document.getElementById("main").focus({ preventScroll: true })));

if (store("collapsed") === "1") root.classList.add("collapsed");
applyTheme();
app.refresh().catch((error) => document.getElementById("main").replaceChildren(
  empty("Cannot open the dashboard", h("p", {}, error.message), h("p", { class: "muted" }, "Use the full address printed by relay dashboard."))));
