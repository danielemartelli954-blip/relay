// Small DOM helpers. Data is only ever set as text, never parsed as HTML.
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "class") el.className = value;
    else if (key === "value") el.value = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  if (tag === "select" && attrs?.value !== undefined) el.value = attrs.value;
  return el;
}

// One icon set: 24x24, 1.75 stroke.
const PATHS = {
  overview: "M4 4h7v7H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 13h7v7H4z",
  projects: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
  memory: "M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11",
  timeline: "M12 7v5l3 2M12 3a9 9 0 1 0 9 9 9 9 0 0 0-9-9z",
  handoffs: "M4 8h13l-3-3M20 16H7l3 3",
  context: "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
  inbox: "M4 13l2-8h12l2 8M4 13v6h16v-6M4 13h5a3 3 0 0 0 6 0h5",
  work: "M4 7h16v12H4zM9 7V5h6v2M4 12h16",
  tasks: "M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2",
  decisions: "M12 3v18M5 7h14l-3 4H5zM19 13H8l-3 4h14",
  lessons: "M12 3a6 6 0 0 0-3 11v3h6v-3a6 6 0 0 0-3-11zM10 21h4",
  knowledge: "M5 6a2 2 0 1 0 0 .1M5 18a2 2 0 1 0 0 .1M19 12a2 2 0 1 0 0 .1M7 6l10 5M7 18l10-5",
  replay: "M5 4v16l13-8z",
  insights: "M4 20V10M10 20V4M16 20v-7M22 20H2",
  mesh: "M6 6a2 2 0 1 0 0 .1M18 6a2 2 0 1 0 0 .1M12 18a2 2 0 1 0 0 .1M7.5 7.5l3.5 9M16.5 7.5l-3.5 9M8 6h8",
  companion: "M5 9a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v6a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4zM12 5V2M9 11v2M15 11v2",
  system: "M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4",
  menu: "M4 7h16M4 12h16M4 17h16",
  collapse: "M15 6l-6 6 6 6",
  relay: "M5 8h10l-3-3M19 16H9l3 3",
  star: "M12 4l2.4 5 5.6.8-4 3.9 1 5.5-5-2.7-5 2.7 1-5.5-4-3.9 5.6-.8z",
  guide: "M5 4h9a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h9M9 8h5",
  sessions: "M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M12 12m-6 0a6 6 0 1 0 12 0a6 6 0 1 0-12 0M12 12L18 6",
};
export function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", PATHS[name]);
  svg.append(path);
  return svg;
}

export async function api(path, body) {
  const options = body
    ? { method: "POST", headers: { "Content-Type": "application/json", "X-Relay": "1" }, body: JSON.stringify(body) }
    : {};
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Relay is not answering. Is relay dashboard still running? Nothing was changed.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `request failed (${response.status})`);
  return data;
}

export function toast(message, bad = false) {
  const el = h("div", { class: bad ? "toast error" : "toast" }, message);
  document.getElementById("toasts").append(el);
  setTimeout(() => el.remove(), bad ? 9000 : 4000);
}

// A button whose work is asynchronous: disabled while running, errors shown.
export function action(label, work, attrs = {}) {
  const button = h("button", { ...attrs, type: "button", class: `btn ${attrs.class || ""}` }, label);
  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      await work();
    } catch (error) {
      toast(error.message, true);
    } finally {
      button.disabled = false;
    }
  });
  return button;
}

// A dialog with fields. Resolves to the values, or null if cancelled. With no fields it is a confirmation.
export function ask(title, { fields = [], text = "", ok = "Save", danger = false } = {}) {
  return new Promise((resolve) => {
    const inputs = fields.map((f) => {
      const control = f.options
        ? h("select", { name: f.name, value: f.value }, f.options.map((o) => h("option", { value: o }, o)))
        : h("input", { name: f.name, required: f.required !== false, maxlength: 300, value: f.value || "" });
      return h("label", { class: "field" }, f.label, control);
    });
    const form = h("form", { method: "dialog" }, h("h2", {}, title), text ? h("p", { class: "muted" }, text) : null, inputs,
      h("div", { class: "row" },
        h("button", { class: `btn primary ${danger ? "danger" : ""}`, value: "ok" }, ok),
        h("button", { class: "btn", value: "cancel", formnovalidate: true }, "Cancel")));
    const dialog = h("dialog", { "aria-label": title }, form);
    dialog.addEventListener("close", () => {
      const values = dialog.returnValue === "ok" ? Object.fromEntries(new FormData(form)) : null;
      dialog.remove();
      resolve(values);
    });
    document.body.append(dialog);
    dialog.showModal();
  });
}

export const when = (iso) => (iso ? new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "never");

export const LABELS = {
  initialized: "Initialized", files_changed: "Code changes", feature_added: "Tasks and features", bug_fixed: "Fixes",
  decision_made: "Decisions", handoff: "Handoffs", verification: "Verification",
};

export const chip = (text, tone = "") => h("span", { class: `chip ${tone}` }, text);

export const empty = (title, ...rest) => h("div", { class: "empty" }, h("h2", {}, title), rest);
