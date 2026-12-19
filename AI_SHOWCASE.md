# Building StratLens with JetBrains AI

## Day 1 | Can two casts count as one round?

A coach needs to know both how often an ability was used and how many rounds contained it. Two casts at the same location can be legitimate. A second import of the same event should never inflate either number.

### Read-only review in PyCharm

Codex submitted this prompt to Junie through JetBrains Air at baseline commit 8833a39.

> Read-only review. Read docs/DECISIONS.md and backend/main.py. Propose a minimal SQLite schema for matches, games and rounds. Suggest pytest cases for duplicate imports, missing coordinates and repeated casts within a round. Explain tradeoffs. Use synthetic examples only. Do not edit files or run commands.

Junie proposed a unique key on (round_id, source_cast_id), preserving missing coordinates as NULL and checking for conflicting payloads before accepting repeated imports. Junie did not change files or run tests.

### Reproduce the design check

Codex wrote a separate [SQLite experiment](tests/test_cast_identity.py). Run uv run pytest -q tests/test_cast_identity.py.

| Synthetic input | Verified result |
| --- | --- |
| Two otherwise identical casts with different IDs | Two events in one distinct round |
| Duplicate event ID in that round | SQLite rejected the insert |
| Both casts missing X | Zero non-null X values |

This checks a database constraint. The importer still needs to distinguish exact replays from conflicting records and handle rollback. Before adopting the key, verify whether source IDs are stable within each round. Developer review and visual evidence are pending.

[Workflow log](WORKFLOW_LOG.md)
