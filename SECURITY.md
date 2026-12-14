# Security

Relay runs locally, makes no network requests and never executes project code. It treats project files and received handoffs as data.

It skips files that usually hold secrets (by name) and masks some token patterns. This is not a secret scanner:
read a handoff before sharing it.

## Reporting a problem
Please use GitHub's private vulnerability reporting on this repository (Security tab). Do not open a public issue with details.
