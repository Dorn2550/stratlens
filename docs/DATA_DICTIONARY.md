# Day 2 data dictionary

This is the internal SQLite contract. Names are independent of the provider feed. [Schema](../backend/db/schema.sql) defines exact nullability, indexes and constraints.

| Table | Row identity | Meaning |
| --- | --- | --- |
| datasets | id | Source class, synthetic or grid. Use a separate ID per version. |
| matches | id, unique dataset_id + source_id | One series, optional patch. |
| games | id, unique match_id + game_number | One map in a series, numbered from 1. |
| rounds | id, unique game_id + round_number | One round, optional duration_ms and winning team. |
| game_players | game_id + player_id | Team and optional agent in one game. |
| round_players | round_id + player_id | Attack or defense. Composite keys enforce game membership. |
| buy_states | round_id + player_id | One intended pre-purchase snapshot in credits. Unknown credits and loadout_value remain NULL. |
| player_positions | round_id + player_id + t_round_ms | Source-space X/Y and optional facing in degrees. |
| utility_events | round_id + source_id | Player, ability and cast origin. Never treat as landing. |
| weapon_events | round_id + source_id | Purchase, equip, pickup or drop. Possession alone cannot prove purchase. |
| spike_events | round_id + source_id | Plant or defuse with optional site and source coordinates. |
| kill_events | round_id + source_id | Victim, optional killer and weapon. |

Use globally namespaced internal IDs and retain provider identities separately. Event IDs are scoped to event type and round. Verify stability before mapping real data. Enable foreign keys for every connection.

Time is integer milliseconds from action phase start. Weapon purchases can use negative offsets. Post-plant time subtracts the plant timestamp. Use half-open intervals. Demo coordinates use arbitrary units and have no map calibration. Preserve partial coordinates, exclude incomplete pairs from spatial layers and report missingness. Filter by dataset before aggregating. Count distinct eligible rounds separately from events.
