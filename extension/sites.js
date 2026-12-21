// Site adapters. `relayExtract` is injected into the active tab only when the user opens the Relay popup
// (activeTab), runs once, and returns. Selection first: it works on every site. The "last answer" and "prompt"
// helpers depend on each site's page structure, which changes without notice, so they are optional extras that
// the user must choose in the preview, and they fail quietly to an empty string.

const RELAY_SITES = {
  "chatgpt.com": "chatgpt", "chat.openai.com": "chatgpt", "claude.ai": "claude_web",
  "gemini.google.com": "gemini", "www.perplexity.ai": "perplexity", "perplexity.ai": "perplexity"
};

function relayProvider(url) {
  try { return RELAY_SITES[new URL(url).hostname] || "web"; } catch (_) { return "web"; }
}

// Must stay self-contained: it is serialised and run inside the page.
function relayExtract(provider) {
  const limit = (t) => (t || "").trim().slice(0, 60000);
  const out = { selection: limit(String(window.getSelection() || "")), lastAnswer: "", prompt: "",
                conversationTitle: (document.title || "").slice(0, 200) };
  const selectors = {
    chatgpt: { answer: '[data-message-author-role="assistant"]', prompt: '[data-message-author-role="user"]' },
    claude_web: { answer: '[data-testid="assistant-message"], .font-claude-response, .font-claude-message',
                  prompt: '[data-testid="user-message"]' },
    gemini: { answer: "model-response message-content, model-response", prompt: "user-query" },
    perplexity: { answer: '[id^="markdown-content"]', prompt: '[data-testid="user-query"], h1' }
  }[provider];
  if (selectors) {
    try {
      const answers = document.querySelectorAll(selectors.answer);
      if (answers.length) out.lastAnswer = limit(answers[answers.length - 1].innerText);
      const prompts = document.querySelectorAll(selectors.prompt);
      if (prompts.length) out.prompt = limit(prompts[prompts.length - 1].innerText).slice(0, 4000);
    } catch (_) { /* the page changed: selection still works */ }
  }
  return out;
}
