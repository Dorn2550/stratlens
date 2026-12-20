"""Read one authorized GRID series at a time. Never apply demo calibration here."""
import json
from pathlib import Path

import zstandard

from .normalize import offsets, xy


def records(path):
    path = Path(path)
    opener = zstandard.open if path.suffix == ".zst" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def casts(envelopes, supplements=()):
    """Yield cast candidates for inspection only. Reject rollback feeds."""
    by_id = {}
    for item in supplements:
        if item.get("in_grid") is True:
            key = item["grid_event_id"]
            if by_id.setdefault(key, item) != item:
                raise ValueError("Conflicting supplement")
    action = None
    round_index = 0
    seen = {}
    for envelope in envelopes:
        for event in envelope["events"]:
            kind = event["type"]
            if "!" in kind:
                raise ValueError("Reversal requires full replay")
            key = event["id"]
            signature = (kind, envelope["occurredAt"], event.get("actor", {}).get("id"))
            if key in seen:
                if signature != seen[key]:
                    raise ValueError("Conflicting GRID identity")
                continue
            seen[key] = signature
            if kind == "game-started-round":
                round_index += 1
                action = None
            elif kind == "round-ended-freezetime":
                action = envelope["occurredAt"]
            elif kind == "game-ended-round":
                action = None
            elif kind == "player-used-ability":
                extra = by_id.get(key, {})
                pos = (extra.get("interpolated") or {}).get("position") or {}
                good = extra.get("quality") == "ok"
                yield dict(source="grid", source_id=key, round_index=round_index,
                           player_id=extra.get("player_id") or event.get("actor", {}).get("id"),
                           ability=extra.get("ability"), quality=extra.get("quality"),
                           t_round_ms=offsets(envelope["occurredAt"], action)[0] if action else None,
                           cast_origin=xy(pos) if good else (None, None))
