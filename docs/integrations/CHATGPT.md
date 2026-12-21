# ChatGPT

**Method: the Send to Relay browser extension, or the clipboard.** Relay does not connect to ChatGPT's servers and
does not use your ChatGPT login.

## Why not an MCP connector

ChatGPT can call custom MCP connectors in developer mode, but (checked 2026-12-18) OpenAI's help page lists
Business, Enterprise and Edu plans, availability on personal plans is not confirmed, and a connector must be a
server ChatGPT reaches over HTTPS from the internet. Relay keeps your files on your computer and opens no public
server, so this route is not used. Source: help.openai.com/en/articles/12584461.

## ChatGPT → Relay (a spec you want built)

With the extension ([BROWSER_EXTENSION.md](BROWSER_EXTENSION.md)): select the spec in the chat, click the Relay
icon, check the preview, choose the project and the destination, **Send to Relay**.

Without it: copy the spec, then in a terminal

```
relay work paste --project . --to claude_code
```

Either way the spec is kept as imported text (data, not instructions); Relay extracts the title, goal,
acceptance criteria, constraints and scope from headings and lists, without any AI.

## Relay → ChatGPT (a review)

```
relay work review <id> --to chatgpt
```

copies a compact review request to the clipboard: the goal, the criteria, what the agent reports, the files that
really changed, and what to check. Paste it in ChatGPT. Bring the answer back with the extension (**Review for a
package**) or:

```
relay work feedback <id> "<ChatGPT's review>" --from chatgpt
relay work rework <id> --use-review
```

The review is stored as untrusted until you send it back as corrections.

## Status in Relay

`relay work providers` shows ChatGPT as **extension** when an extension is paired on this computer, otherwise
**manual**. Never "connected".
