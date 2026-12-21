# A2A (Agent2Agent): not used, and why

A2A (v1.0, March 2026; since August 2026 part of the Agentic AI Foundation) lets agents that run as network
services discover each other (Agent Cards) and exchange tasks over HTTP. Sources: linuxfoundation.org (A2A v1.0
announcement), aaif.io/blog/a2a-joins-aaif.

Relay does not implement it today:

- **The tools Relay connects are not A2A agents.** Claude Code, Codex and Gemini CLI are local programs that speak
  MCP; ChatGPT, Claude and Gemini on the web expose neither A2A nor a local API. An A2A endpoint in Relay would
  have no one to talk to.
- **It would mean running a network service.** Relay keeps work on your computer and opens no port.
- **The concepts map cleanly**, so it can be added later without changing the packages: an A2A Task ↔ a work
  package, Task states ↔ Relay states, Artifacts ↔ result artifacts, an Agent Card ↔ a provider's capabilities.

Revisit when a tool you use exposes an A2A endpoint you can reach locally.
