# AI workflow log

## Day 1 | Codex | Foundation
- Problem: Bootstrap a reproducible project without publishing restricted data.
- AI action: Codex prepared the repository, architecture notes and SQLite health check.
- Human review and time saved: Pending review. No time estimate recorded.

## JetBrains session template
- Problem:
- AI action (tool and prompt):
- Human changes, verification, estimated time saved and evidence link:

## Day 1 | Junie in JetBrains Air | Cast identity
- Problem: Repeated casts can inflate round frequency, while deduplicating by coordinates can erase legitimate casts.
- AI action: Junie reviewed the design in PyCharm and suggested scoped event IDs, nullable coordinates and synthetic regression cases. [Prompt and findings](AI_SHOWCASE.md)
- Verification: Codex ran a separate SQLite experiment. Two casts survived in one round and a duplicate key failed. Developer review pending. No time savings claimed.

## Day 2 | Codex | Synthetic database
- Problem: Test the Day 1 identity proposal without licensed match files.
- AI action: Codex implemented the SQLite schema, fixture and integration tests using the prior Junie review. No new Junie session.
- Verification: Duplicate seeding, conflict rollback, NULL preservation and game membership checked with pytest. Human review pending. No time estimate recorded.
