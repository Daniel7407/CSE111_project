"""
Import a player's live data from the official Brawl Stars API
(https://developer.brawlstars.com) into Checkpoint2-dbase.sqlite3.

What one import does, inside a single transaction:
  1. GET /players/{tag}            -> upsert the player and all their brawlers
  2. GET /players/{tag}/battlelog  -> the last ~25 battles
  3. For each 3v3 battle not already stored (same player + same battle_time):
       - add missing GameModes / Maps / Brawlers
       - add missing participants (GET /players/{tag} for each, run in parallel)
       - add their clubs if missing (GET /clubs/{tag}, which also gives member roles)
       - insert the Match and its 6 MatchParticipants
       - upsert each participant's PlayerBrawlers row with the power/trophies seen in battle
Battles without two teams (Showdown, Duels, etc.) are skipped: MatchParticipants.team_number must be 1 or 2.

API key: put BRAWL_STARS_API_KEY=<your key> in the .env file next to this file
(copy .env.example to start). A real environment variable of the same name takes
precedence. The key can only be changed on the server: the website can see whether a
key is set, but cannot read or change it. Keys are tied to the IP addresses you list
when creating them at developer.brawlstars.com.
"""

import hashlib
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

API = "https://api.brawlstars.com/v1"
ENV_FILE = Path(__file__).resolve().parent / ".env"
KEY_NAME = "BRAWL_STARS_API_KEY"
TAG_CHARS = "0289PYLQGRJCUV"  # the only characters used in Brawl Stars tags
CLUB_TYPES = {"open", "inviteOnly", "closed"}
ROLES = {"member", "senior", "vicePresident", "president"}


class ApiError(Exception):
    pass


# --------------------------------------------------------------------- key
def read_env_file(path=None):
    """Minimal .env parser (KEY=value per line, # comments, optional quotes / 'export')."""
    path = path or ENV_FILE
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name] = value
    return values


def get_key():
    """Read on every import, so editing .env takes effect without restarting the server."""
    key = os.environ.get(KEY_NAME, "").strip()
    if key:
        return key, f"environment variable {KEY_NAME}"
    key = read_env_file().get(KEY_NAME, "").strip()
    if key and not key.startswith("<"):
        return key, ENV_FILE.name
    return None, None


def public_ip():
    """The IP address the API will see; it must be listed on the key."""
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=5) as r:
            return r.read().decode().strip()
    except Exception:
        return None


# --------------------------------------------------------------------- HTTP
def normalize_tag(tag):
    t = str(tag or "").strip().upper().replace("O", "0").lstrip("#")
    if not t or any(c not in TAG_CHARS for c in t):
        raise ApiError(f"'{tag}' is not a valid Brawl Stars tag (allowed characters: {TAG_CHARS}).")
    return "#" + t


def make_fetcher(key):
    def fetch(path):
        req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                detail = json.loads(e.read().decode("utf-8"))
                msg = detail.get("message") or detail.get("reason") or ""
            except Exception:
                msg = ""
            if e.code == 403:
                ip = public_ip()
                raise ApiError("403 Access denied: the API key is invalid or doesn't allow this computer's IP address"
                               + (f" ({ip})" if ip else "") + ". Create or edit a key at developer.brawlstars.com with this IP.")
            if e.code == 404:
                raise ApiError(f"404 Not found: {path}")
            if e.code == 429:
                raise ApiError("429 Rate limited by the Brawl Stars API. Wait a moment and try again.")
            if e.code == 503:
                raise ApiError("503 The Brawl Stars API is under maintenance. Try again later.")
            raise ApiError(f"HTTP {e.code} from the Brawl Stars API. {msg}".strip())
        except urllib.error.URLError as e:
            raise ApiError(f"Could not reach api.brawlstars.com: {e.reason}")
    return fetch


def q(tag):
    return urllib.parse.quote(tag, safe="")


# --------------------------------------------------------------------- DB helpers
def _club_row(club):
    ctype = club.get("type")
    if ctype not in CLUB_TYPES:
        return None
    return (club["tag"], club.get("name") or club["tag"], ctype,
            max(0, int(club.get("requiredTrophies") or 0)), max(0, int(club.get("trophies") or 0)))


def _upsert_club(conn, club, stats):
    row = _club_row(club)
    if not row:
        return False
    existed = conn.execute("SELECT 1 FROM Clubs WHERE club_tag = ?", (row[0],)).fetchone()
    conn.execute("""INSERT INTO Clubs (club_tag, club_name, club_type, required_trophies, total_trophies)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(club_tag) DO UPDATE SET club_name = excluded.club_name, club_type = excluded.club_type,
                      required_trophies = excluded.required_trophies, total_trophies = excluded.total_trophies""", row)
    if not existed:
        stats["new_clubs"] += 1
    return True


def _upsert_player(conn, prof, club_tag, role, stats):
    if not club_tag or role not in ROLES:
        club_tag, role = None, None
    existed = conn.execute("SELECT 1 FROM Players WHERE player_tag = ?", (prof["tag"],)).fetchone()
    # ranked_elo is not provided by the official API, so an existing value is kept
    conn.execute("""INSERT INTO Players (player_tag, player_name, trophies, three_vs_three_victories, ranked_elo, club_tag, club_role)
                    VALUES (?, ?, ?, ?, NULL, ?, ?)
                    ON CONFLICT(player_tag) DO UPDATE SET player_name = excluded.player_name, trophies = excluded.trophies,
                      three_vs_three_victories = excluded.three_vs_three_victories,
                      club_tag = excluded.club_tag, club_role = excluded.club_role""",
                 (prof["tag"], prof.get("name") or prof["tag"], max(0, int(prof.get("trophies") or 0)),
                  max(0, int(prof.get("3vs3Victories") or 0)), club_tag, role))
    stats["new_players" if not existed else "updated_players"] += 1


def _ensure_brawler(conn, b, stats):
    if not conn.execute("SELECT 1 FROM Brawlers WHERE brawler_id = ?", (b["id"],)).fetchone():
        name = b.get("name") or str(b["id"])
        if conn.execute("SELECT 1 FROM Brawlers WHERE brawler_name = ?", (name,)).fetchone():
            name = f"{name} ({b['id']})"
        conn.execute("INSERT INTO Brawlers (brawler_id, brawler_name, archetype) VALUES (?, ?, NULL)", (b["id"], name))
        stats["new_brawlers"] += 1


def _upsert_player_brawler(conn, tag, b, prestige=None, streak=None):
    power = min(11, max(1, int(b.get("power") or 1)))
    trophies = max(0, int(b.get("trophies") or 0))
    conn.execute("""INSERT INTO PlayerBrawlers (player_tag, brawler_id, power_level, trophies, prestige_level, current_win_streak)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(player_tag, brawler_id) DO UPDATE SET power_level = excluded.power_level,
                      trophies = excluded.trophies,
                      prestige_level = COALESCE(excluded.prestige_level, PlayerBrawlers.prestige_level),
                      current_win_streak = COALESCE(excluded.current_win_streak, PlayerBrawlers.current_win_streak)""",
                 (tag, b["id"], power, trophies, prestige, streak))


def _mode_id(conn, mode_name, stats):
    row = conn.execute("SELECT mode_id FROM GameModes WHERE mode_name = ?", (mode_name,)).fetchone()
    if row:
        return row[0]
    new_id = conn.execute("SELECT COALESCE(MAX(mode_id), 0) + 1 FROM GameModes").fetchone()[0]
    conn.execute("INSERT INTO GameModes (mode_id, mode_name) VALUES (?, ?)", (new_id, mode_name))
    stats["new_modes"] += 1
    return new_id


def _map_id(conn, map_name, mode_id, stats):
    row = conn.execute("SELECT map_id FROM Maps WHERE map_name = ? AND mode_id = ?", (map_name, mode_id)).fetchone()
    if row:
        return row[0]
    cur = conn.execute("INSERT INTO Maps (map_name, mode_id) VALUES (?, ?)", (map_name, mode_id))
    stats["new_maps"] += 1
    return cur.lastrowid


def _opposite(result):
    return {"victory": "defeat", "defeat": "victory"}.get(result, "draw")


# --------------------------------------------------------------------- import
def import_player(conn, raw_tag, fetch, workers=8):
    """Runs on an open connection; the caller owns the transaction."""
    tag = normalize_tag(raw_tag)
    stats = {k: 0 for k in ("new_players", "updated_players", "new_clubs", "new_brawlers", "new_maps",
                            "new_modes", "battles_in_log", "new_matches", "duplicates", "skipped_not_3v3",
                            "skipped_other", "api_calls")}
    calls = [0]
    lock = threading.Lock()

    def get(path):
        with lock:
            calls[0] += 1
        return fetch(path)

    clubs = {}  # club_tag -> club JSON (or None if unavailable)

    def club_for(club_tag):
        if club_tag not in clubs:
            try:
                clubs[club_tag] = get(f"/clubs/{q(club_tag)}")
            except ApiError:
                clubs[club_tag] = None
        return clubs[club_tag]

    def store_profile(prof):
        ctag = (prof.get("club") or {}).get("tag")
        role = None
        if ctag:
            club = club_for(ctag)
            if club and _upsert_club(conn, club, stats):
                role = next((m.get("role") for m in club.get("members", []) if m.get("tag") == prof["tag"]), "member")
            else:
                ctag = None
        _upsert_player(conn, prof, ctag, role, stats)

    # 1. the player and their brawlers
    prof = get(f"/players/{q(tag)}")
    store_profile(prof)
    for b in prof.get("brawlers", []):
        _ensure_brawler(conn, b, stats)
        _upsert_player_brawler(conn, prof["tag"], b, b.get("prestigeLevel"), b.get("currentWinStreak"))

    # 2. battle log
    items = get(f"/players/{q(tag)}/battlelog").get("items", [])
    stats["battles_in_log"] = len(items)

    usable = []
    for it in items:
        battle, event = it.get("battle") or {}, it.get("event") or {}
        teams = battle.get("teams")
        if not teams or len(teams) != 2:
            stats["skipped_not_3v3"] += 1
            continue
        map_name = event.get("map")
        mode = event.get("mode") if event.get("mode") not in (None, "unknown") else battle.get("mode")
        result = battle.get("result")
        if not map_name or not mode or result not in ("victory", "defeat", "draw"):
            stats["skipped_other"] += 1
            continue
        if conn.execute("""SELECT 1 FROM Matches m JOIN MatchParticipants mp ON mp.match_id = m.match_id
                           WHERE m.battle_time = ? AND mp.player_tag = ?""", (it["battleTime"], tag)).fetchone():
            stats["duplicates"] += 1
            continue
        usable.append((it, battle, map_name, mode, result))

    # 3. fetch profiles of participants we don't have yet, in parallel
    needed = sorted({p["tag"] for _, battle, *_ in usable for team in battle["teams"] for p in team
                     if not conn.execute("SELECT 1 FROM Players WHERE player_tag = ?", (p["tag"],)).fetchone()})

    def safe_profile(t):
        try:
            return get(f"/players/{q(t)}")
        except ApiError:
            return None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        profiles = dict(zip(needed, ex.map(safe_profile, needed)))
        # prefetch their clubs too
        club_tags = sorted({(p.get("club") or {}).get("tag") for p in profiles.values() if p} - {None} - set(clubs))
        for ctag, club in zip(club_tags, ex.map(lambda c: safe_club(get, c), club_tags)):
            clubs[ctag] = club

    for t, p in profiles.items():
        if p:
            store_profile(p)

    # 4. insert matches
    inserted = []
    for it, battle, map_name, mode, result in usable:
        teams = battle["teams"]
        everyone = [p for team in teams for p in team]
        if any(not conn.execute("SELECT 1 FROM Players WHERE player_tag = ?", (p["tag"],)).fetchone() for p in everyone):
            stats["skipped_other"] += 1  # a participant's profile couldn't be fetched
            continue
        mid = _map_id(conn, map_name, _mode_id(conn, mode, stats), stats)
        my_team = next(i for i, team in enumerate(teams) if any(p["tag"] == tag for p in team))
        fp = hashlib.sha256(json.dumps([it["battleTime"], mode, map_name, sorted(p["tag"] for p in everyone)]).encode()).hexdigest()
        if conn.execute("SELECT 1 FROM Matches WHERE fingerprint = ?", (fp,)).fetchone():
            stats["duplicates"] += 1
            continue
        cur = conn.execute("""INSERT INTO Matches (map_id, battle_time, battle_type, duration, fingerprint)
                              VALUES (?, ?, ?, ?, ?)""",
                           (mid, it["battleTime"], battle.get("type") or "unknown",
                            battle.get("duration") if (battle.get("duration") or 0) >= 0 else None, fp))
        match_id = cur.lastrowid
        for i, team in enumerate(teams):
            team_result = result if i == my_team else _opposite(result)
            for p in team:
                b = p.get("brawler") or {}
                _ensure_brawler(conn, b, stats)
                conn.execute("""INSERT INTO MatchParticipants (match_id, player_tag, brawler_id, team_number, result)
                                VALUES (?, ?, ?, ?, ?)""", (match_id, p["tag"], b["id"], i + 1, team_result))
                if p["tag"] != prof["tag"]:  # the main player's brawlers already came from their profile
                    _upsert_player_brawler(conn, p["tag"], b)
        stats["new_matches"] += 1
        inserted.append(match_id)

    stats["api_calls"] = calls[0]
    return {"player_tag": prof["tag"], "player_name": prof.get("name"), "stats": stats, "match_ids": inserted}


def safe_club(get, club_tag):
    try:
        return get(f"/clubs/{q(club_tag)}")
    except ApiError:
        return None
