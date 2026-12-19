# Architecture decisions

## Storage
Use SQLite for local analytics and saved plans. Enable foreign keys per connection. Keep raw GRID data private. Use separate synthetic fixtures until usage rights are confirmed. Store map calibration, agent metadata and counter suggestions in versioned JSON.

## Boundaries
GRID adapter -> normalized events -> SQLite -> FastAPI services -> React and Zustand -> SVG tactical board. Export reports with pandas and openpyxl. Scope the first release to two supported maps.

## Evidence
Separate cast origins from inferred zones and purchases from possession. Count distinct eligible rounds and matches. Show missing evidence explicitly. Use only pre-decision features for economy estimates.

## UI
Share scoutMode, filters and pinnedContext across Overview, Defense Scout, Execute & Afterplant, Zone & Replay and Tactical Board. Preserve the map and filter snapshot for each pin. Keep public guest plans isolated.
