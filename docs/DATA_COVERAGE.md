# Day 2 coverage

## Source review

[Devpost resources](https://cloud9.devpost.com/resources) link to the [official starter](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter) and its [license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md). Use is restricted to eligible registered participants during the permitted period. Keep licensed files, extracts, indexes and derived databases outside Git. Review AI processing and public display restrictions before use.

No official match files were inspected. Participant eligibility and registration were not verified. The starter documents compressed event streams and a separate cast position/aim supplement. Check supplement availability per series. Neither aim nor cast position confirms landing.

## Synthetic smoke fixture

| Area | Seed coverage | Real feed checks pending |
| --- | --- | --- |
| Identity | 1 series, 1 game, 2 rounds, 2 fictional players | Stable event keys, patch and roster changes |
| Movement | 4 samples at 5 seconds | Sampling gaps, axes, map transform, facing |
| Utility | 3 casts, 2 complete origins, 1 missing X | Cast IDs, timing, aim and supplement joins |
| Economy | 4 snapshots, 2 purchases and 2 equips | Snapshot phase, carry-over, credits and transfers |
| Outcomes | 2 plants, 1 defuse, 2 kills | Action start, end markers, winner and no-plant rounds |

The fixture tests storage only. It cannot validate gameplay timing, prediction quality or map accuracy. No match statistics should be inferred from it.

## Next inspection

After authorization, stream one to three series outside the repository. Compare source and normalized counts by game and round. Check timestamp units and conflicting event IDs. Record only permitted aggregate coverage. Keep official and synthetic runs separate.
