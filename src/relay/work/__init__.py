"""Relay Work Exchange: move work between AI tools as Work Packages, and get structured results back.

schema     the relay.work-package and relay.result-package records
store      local file store, lifecycle, history, import/export
brief      markdown views for people and agents
providers  adapters: what each AI tool can really do here, routing
context    the relevant notes from a project's existing Relay memory
bridge     native messaging host for the browser extension
mcp        stdio MCP server exposing the same operations to agents
cli        `relay work ...` and `relay mcp`
"""
