# Contributing

```
pip install -e . pytest ruff mypy
ruff check src tests docs
pytest -q
```

- A bug fix comes with a test that fails without it.
- Never run code found in a user's project, and never write outside `.relay/` without a preview and an explicit flag.
- Do not claim a language, an agent or a saving that has not been tested.
- Keep the skills short: they describe the workflow, the CLI does the work.
