PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Clubs (
    club_tag TEXT PRIMARY KEY,
    club_name TEXT NOT NULL,
    club_type TEXT NOT NULL CHECK (club_type IN ('open', 'inviteOnly', 'closed')),
    required_trophies INTEGER NOT NULL DEFAULT 0 CHECK (required_trophies >= 0),
    total_trophies INTEGER NOT NULL DEFAULT 0 CHECK (total_trophies >= 0)
);

CREATE TABLE IF NOT EXISTS Players (
    player_tag TEXT PRIMARY KEY,
    player_name TEXT NOT NULL,
    trophies INTEGER NOT NULL DEFAULT 0 CHECK (trophies >= 0),
    three_vs_three_victories INTEGER NOT NULL DEFAULT 0 CHECK (three_vs_three_victories >= 0),
    ranked_elo INTEGER CHECK (ranked_elo >= 0),
    club_tag TEXT REFERENCES Clubs(club_tag) ON UPDATE CASCADE ON DELETE RESTRICT,
    club_role TEXT CHECK (club_role IN ('president', 'vicePresident', 'senior', 'member')),
    CHECK ((club_tag IS NULL AND club_role IS NULL)
        OR (club_tag IS NOT NULL AND club_role IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS Brawlers (
    brawler_id INTEGER PRIMARY KEY,
    brawler_name TEXT NOT NULL UNIQUE,
    archetype TEXT CHECK (archetype IN (
        'Assassin', 'Tank', 'Support', 'Controller',
        'Marksman', 'Damage Dealer', 'Artillery'))
);

CREATE TABLE IF NOT EXISTS GameModes (
    mode_id INTEGER PRIMARY KEY,
    mode_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS Maps (
    map_id INTEGER PRIMARY KEY,
    map_name TEXT NOT NULL,
    mode_id INTEGER NOT NULL,
    creator_tag TEXT REFERENCES Players(player_tag) ON UPDATE CASCADE ON DELETE SET NULL,
    is_official INTEGER CHECK (is_official IN (0, 1)),
    UNIQUE (map_name, mode_id),
    CHECK (is_official = 0 OR creator_tag IS NULL),
    FOREIGN KEY (mode_id) REFERENCES GameModes(mode_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS Matches (
    match_id INTEGER PRIMARY KEY,
    map_id INTEGER NOT NULL REFERENCES Maps(map_id),
    battle_time TEXT NOT NULL,
    battle_type TEXT NOT NULL,
    duration INTEGER CHECK (duration >= 0),
    fingerprint TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS PlayerBrawlers (
    player_tag TEXT NOT NULL REFERENCES Players(player_tag) ON DELETE CASCADE,
    brawler_id INTEGER NOT NULL REFERENCES Brawlers(brawler_id),
    power_level INTEGER NOT NULL DEFAULT 1 CHECK (power_level BETWEEN 1 AND 11),
    trophies INTEGER NOT NULL DEFAULT 0 CHECK (trophies >= 0),
    prestige_level INTEGER CHECK (prestige_level >= 0),
    current_win_streak INTEGER CHECK (current_win_streak >= 0),
    PRIMARY KEY (player_tag, brawler_id)
);

CREATE TABLE IF NOT EXISTS MatchParticipants (
    match_id INTEGER NOT NULL REFERENCES Matches(match_id) ON DELETE CASCADE,
    player_tag TEXT NOT NULL REFERENCES Players(player_tag),
    brawler_id INTEGER NOT NULL REFERENCES Brawlers(brawler_id),
    team_number INTEGER NOT NULL CHECK (team_number IN (1, 2)),
    result TEXT NOT NULL CHECK (result IN ('victory', 'defeat', 'draw')),
    PRIMARY KEY (match_id, player_tag)
);

-- Internal collector progress tables; not part of the eight-table ER model.
CREATE TABLE IF NOT EXISTS CrawlQueue (
    tag TEXT PRIMARY KEY,
    priority INTEGER NOT NULL DEFAULT 2,
    fetched INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS CrawlClubs (
    tag TEXT PRIMARY KEY,
    fetched INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS CrawlErrors (
    kind TEXT,
    identifier TEXT,
    error TEXT,
    at TEXT DEFAULT CURRENT_TIMESTAMP
);
