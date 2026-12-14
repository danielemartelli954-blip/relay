# Mesh: several projects

Put the projects side by side in one folder and run there:

```
relay mesh init              # who imports whom; this is the baseline
relay mesh impact shop-core  # what changed in shop-core since the baseline, and who uses it
relay mesh migrate shop-core # preview edits for renamed symbols; --write applies them
relay mesh sync              # accept the current code as the new baseline
```

Python and JavaScript/TypeScript static imports only. Risk levels are rules (removed or renamed: high; signature: medium; body: low),
not measurements. `migrate` edits other projects' files: read the preview. On 7 projects with 270 files a scan took about 12 seconds.
