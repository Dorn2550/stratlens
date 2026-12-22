PRAGMA foreign_keys = ON;
BEGIN;
CREATE TABLE IF NOT EXISTS datasets(
 id TEXT PRIMARY KEY NOT NULL, source TEXT NOT NULL CHECK(source IN ('synthetic','grid'))
);
CREATE TABLE IF NOT EXISTS matches(
 id TEXT PRIMARY KEY NOT NULL, dataset_id TEXT NOT NULL REFERENCES datasets,
 source_id TEXT NOT NULL, patch TEXT, UNIQUE(dataset_id,source_id)
);
CREATE TABLE IF NOT EXISTS games(
 id TEXT PRIMARY KEY NOT NULL, match_id TEXT NOT NULL REFERENCES matches,
 game_number INTEGER NOT NULL CHECK(game_number>0), map TEXT NOT NULL, UNIQUE(match_id,game_number)
);
CREATE TABLE IF NOT EXISTS rounds(
 id TEXT PRIMARY KEY NOT NULL, game_id TEXT NOT NULL REFERENCES games,
 round_number INTEGER NOT NULL CHECK(round_number>0), duration_ms INTEGER CHECK(duration_ms>=0),
 winner TEXT, UNIQUE(game_id,round_number)
);
CREATE TABLE IF NOT EXISTS game_players(
 game_id TEXT NOT NULL REFERENCES games, player_id TEXT NOT NULL, team TEXT NOT NULL,
 agent TEXT, PRIMARY KEY(game_id,player_id)
);
CREATE TABLE IF NOT EXISTS round_players(
 round_id TEXT NOT NULL REFERENCES rounds, player_id TEXT NOT NULL,
 game_id TEXT NOT NULL, side TEXT NOT NULL CHECK(side IN ('attack','defense')),
 PRIMARY KEY(round_id,player_id), FOREIGN KEY(game_id,player_id) REFERENCES game_players,
 FOREIGN KEY(round_id,game_id) REFERENCES rounds(id,game_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS round_game ON rounds(id,game_id);
CREATE TABLE IF NOT EXISTS buy_states(
 round_id TEXT NOT NULL, player_id TEXT NOT NULL, credits INTEGER CHECK(credits>=0),
 loadout_value INTEGER CHECK(loadout_value>=0), PRIMARY KEY(round_id,player_id),
 FOREIGN KEY(round_id,player_id) REFERENCES round_players
);
CREATE TABLE IF NOT EXISTS player_positions(
 round_id TEXT NOT NULL, player_id TEXT NOT NULL, t_round_ms INTEGER NOT NULL CHECK(t_round_ms>=0),
 x REAL,y REAL, facing_deg REAL, PRIMARY KEY(round_id,player_id,t_round_ms),
 FOREIGN KEY(round_id,player_id) REFERENCES round_players
);
CREATE TABLE IF NOT EXISTS utility_events(
 round_id TEXT NOT NULL, source_id TEXT NOT NULL, player_id TEXT NOT NULL,
 t_round_ms INTEGER NOT NULL CHECK(t_round_ms>=0), ability TEXT NOT NULL,
 cast_x REAL, cast_y REAL, PRIMARY KEY(round_id,source_id),
 FOREIGN KEY(round_id,player_id) REFERENCES round_players
);
CREATE TABLE IF NOT EXISTS weapon_events(
 round_id TEXT NOT NULL, source_id TEXT NOT NULL, player_id TEXT NOT NULL,
 t_round_ms INTEGER NOT NULL, weapon TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('purchase','equip','drop','pickup')),
 PRIMARY KEY(round_id,source_id), FOREIGN KEY(round_id,player_id) REFERENCES round_players
);
CREATE TABLE IF NOT EXISTS weapon_instances(
 round_id TEXT NOT NULL, source_id TEXT NOT NULL,
 instance_id TEXT NOT NULL CHECK(length(trim(instance_id))>0),
 PRIMARY KEY(round_id,source_id),
 FOREIGN KEY(round_id,source_id) REFERENCES weapon_events ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS spike_events(
 round_id TEXT NOT NULL REFERENCES rounds, source_id TEXT NOT NULL,
 t_round_ms INTEGER NOT NULL CHECK(t_round_ms>=0), kind TEXT NOT NULL, site TEXT,x REAL,y REAL,
 PRIMARY KEY(round_id,source_id)
);
CREATE TABLE IF NOT EXISTS kill_events(
 round_id TEXT NOT NULL, source_id TEXT NOT NULL, t_round_ms INTEGER NOT NULL CHECK(t_round_ms>=0),
 killer TEXT,victim TEXT NOT NULL,weapon TEXT, PRIMARY KEY(round_id,source_id),
 FOREIGN KEY(round_id,killer) REFERENCES round_players,
 FOREIGN KEY(round_id,victim) REFERENCES round_players
);
CREATE INDEX IF NOT EXISTS positions_time ON player_positions(round_id,t_round_ms);
CREATE INDEX IF NOT EXISTS utility_ability ON utility_events(ability,round_id);
CREATE INDEX IF NOT EXISTS weapon_time ON weapon_events(round_id,t_round_ms);
COMMIT;
