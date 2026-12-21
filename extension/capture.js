// The preview: what will be sent is visible and editable before anything leaves the page.
const $ = (id) => document.getElementById(id);
const page = { url: "", provider: "web", conversationTitle: "", lastAnswer: "", prompt: "" };

function relay(body) {
  return new Promise((resolve) => chrome.runtime.sendMessage({ relay: true, body }, resolve));
}

function say(text, bad = false) {
  $("status").textContent = text;
  $("status").className = bad ? "bad" : "good";
}

function titleFrom(text) {
  const line = (text.split("\n").find((l) => l.trim()) || "").replace(/^[#*\s-]+|[*\s]+$/g, "");
  return line.slice(0, 120);
}

function count() {
  const n = $("text").value.length;
  $("count").textContent = n ? `${n.toLocaleString()} characters` : "";
}

async function readPage() {
  const stored = (await chrome.storage.session.get("pending")).pending;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  page.url = stored?.url || tab?.url || "";
  page.provider = relayProvider(page.url);
  let found = null;
  if (tab?.id && /^https?:/.test(tab.url || "")) {
    try {
      const [run] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: relayExtract, args: [page.provider] });
      found = run?.result || null;
    } catch (_) { /* pages the browser protects: the selection from the menu still works */ }
  }
  page.conversationTitle = found?.conversationTitle || stored?.title || tab?.title || "";
  page.lastAnswer = found?.lastAnswer || "";
  page.prompt = found?.prompt || "";
  const text = stored?.text || found?.selection || "";
  if (stored) await chrome.storage.session.remove("pending");
  $("text").value = text;
  $("title").placeholder = titleFrom(text) || "Taken from the text";
  $("use-answer").hidden = !page.lastAnswer;
  $("prompt-hint").textContent = page.prompt ? "" : "(not found on this page)";
  $("with-prompt").disabled = !page.prompt;
  count();
}

async function connect() {
  const ping = await relay({ type: "ping" });
  if (!ping?.ok) {
    $("link").textContent = "not connected";
    $("link").className = "pill bad";
    say(ping?.error || "Relay is not reachable.", true);
    $("send").disabled = true;
    return;
  }
  $("link").textContent = "connected";
  $("link").className = "pill good";
  const projects = await relay({ type: "projects" });
  for (const p of projects?.projects || []) {
    const o = new Option(p.name, p.path);
    o.title = p.path;
    $("project").add(o);
  }
  const recent = await relay({ type: "recent" });
  for (const p of recent?.packages || []) $("package").add(new Option(`${p.id} · ${p.title} (${p.status})`, p.id));
}

$("use-answer").addEventListener("click", () => {
  $("text").value = page.lastAnswer;
  $("title").placeholder = titleFrom(page.lastAnswer);
  count();
});
$("text").addEventListener("input", count);

$("new").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = $("text").value;
  if (!text.trim()) return say("Select some text on the page, or use the last answer.", true);
  $("send").disabled = true;
  const answer = await relay({ type: "capture", payload: {
    text, title: $("title").value.trim() || null, provider: page.provider, url: page.url || null,
    conversation_title: page.conversationTitle || null, application: navigator.userAgentData?.brands?.[0]?.brand || "",
    prompt: $("with-prompt").checked ? page.prompt : null, project: $("project").value || null,
    destination: $("destination").value || null, approve: $("approve").checked
  }});
  $("send").disabled = false;
  if (!answer?.ok) return say(answer?.error || "Relay refused it.", true);
  say(answer.duplicate ? `Already in Relay as ${answer.id}.`
    : `Sent: ${answer.id} (${answer.status}). In a terminal: relay work open ${answer.id}`);
});

$("review").addEventListener("submit", async (e) => {
  e.preventDefault();
  const answer = await relay({ type: "attach", package: $("package").value, text: $("review-text").value, kind: "review" });
  if (!answer?.ok) return say(answer?.error || "Relay refused it.", true);
  say(`Review attached to ${answer.id}. Next: relay work rework ${answer.id} --use-review`);
});

for (const [tab, form] of [["tab-new", "new"], ["tab-review", "review"]]) {
  $(tab).addEventListener("click", () => {
    for (const [t, f] of [["tab-new", "new"], ["tab-review", "review"]]) {
      $(t).setAttribute("aria-selected", String(t === tab));
      $(f).hidden = f !== form;
    }
    if (form === "review" && !$("review-text").value) $("review-text").value = $("text").value;
  });
}

readPage().then(connect);
