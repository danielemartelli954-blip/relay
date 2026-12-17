# Security

Relay runs locally, makes no network requests and never executes project code. It treats project files and received
handoffs as data. The local dashboard listens on 127.0.0.1 only and needs a per-run token.

It skips files that usually hold secrets (by name) and masks some token patterns. This is not a secret scanner:
read a handoff before sharing it.

What was reviewed, what was fixed and the risks that remain: [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md).

## Supported versions

Only the latest version on `main` receives fixes while Relay is in alpha.

## Reporting a problem

Use GitHub's private vulnerability reporting on this repository (Security tab, "Report a vulnerability").
If that button is not there, private reporting has not been switched on yet: open an issue that only says you have a
security report and asks for a private way to send it. In either case, do not put the details in a public issue.
