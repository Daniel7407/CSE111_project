
#!/usr/bin/env python3
"""Collect a bounded, resumable Brawl Stars dataset into SQLite."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import sqlite3
import sys
import time
from urllib.parse import quote

import requests

BASE = "https://api.brawlstars.com/v1"

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS Clubs (
 club_tag TEXT PRIMARY KEY, club_name TEXT NOT NULL, club_type TEXT NOT NULL
 CHECK(club_type IN ('open','inviteOnly','closed')),
 required_trophies INTEGER NOT NULL DEFAULT 0 CHECK(required_trophies>=0),
 total_trophies INTEGER NOT NULL DEFAULT 0 CHECK(total_trophies>=0)
);
CREATE TABLE IF NOT EXISTS Players (
 player_tag TEXT PRIMARY KEY, player_name TEXT NOT NULL,
 trophies INTEGER NOT NULL DEFAULT 0 CHECK(trophies>=0),
 three_vs_three_victories INTEGER NOT NULL DEFAULT 0 CHECK(three_vs_three_victories>=0),
 ranked_elo INTEGER CHECK(ranked_elo>=0),
 club_tag TEXT REFERENCES Clubs(club_tag) ON UPDATE CASCADE ON DELETE RESTRICT,
 club_role TEXT CHECK(club_role IN ('president','vicePresident','senior','member')),
 CHECK ((club_tag IS NULL AND club_role IS NULL) OR (club_tag IS NOT NULL AND club_role IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS Brawlers (
 brawler_id INTEGER PRIMARY KEY, brawler_name TEXT NOT NULL UNIQUE,
 archetype TEXT CHECK(archetype IN ('Assassin','Tank','Support','Controller','Marksman','Damage Dealer','Artillery'))
);
CREATE TABLE IF NOT EXISTS GameModes (mode_id INTEGER PRIMARY KEY, mode_name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS Maps (
 map_id INTEGER PRIMARY KEY, map_name TEXT NOT NULL, mode_id INTEGER NOT NULL,
 creator_tag TEXT REFERENCES Players(player_tag) ON UPDATE CASCADE ON DELETE SET NULL,
 is_official INTEGER CHECK(is_official IN (0,1)),
 UNIQUE(map_name,mode_id),
 CHECK(is_official=0 OR creator_tag IS NULL),
 FOREIGN KEY(mode_id) REFERENCES GameModes(mode_id) ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE TABLE IF NOT EXISTS Matches (
 match_id INTEGER PRIMARY KEY, map_id INTEGER NOT NULL REFERENCES Maps(map_id),
 battle_time TEXT NOT NULL, battle_type TEXT NOT NULL,
 duration INTEGER CHECK(duration>=0), fingerprint TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS PlayerBrawlers (
 player_tag TEXT NOT NULL REFERENCES Players(player_tag) ON DELETE CASCADE,
 brawler_id INTEGER NOT NULL REFERENCES Brawlers(brawler_id),
 power_level INTEGER NOT NULL DEFAULT 1 CHECK(power_level BETWEEN 1 AND 11),
 trophies INTEGER NOT NULL DEFAULT 0 CHECK(trophies>=0),
 prestige_level INTEGER CHECK(prestige_level>=0),
 current_win_streak INTEGER CHECK(current_win_streak>=0),
 PRIMARY KEY(player_tag,brawler_id)
);
CREATE TABLE IF NOT EXISTS MatchParticipants (
 match_id INTEGER NOT NULL REFERENCES Matches(match_id) ON DELETE CASCADE,
 player_tag TEXT NOT NULL REFERENCES Players(player_tag),
 brawler_id INTEGER NOT NULL REFERENCES Brawlers(brawler_id),
 team_number INTEGER NOT NULL CHECK(team_number IN (1,2)),
 result TEXT NOT NULL CHECK(result IN ('victory','defeat','draw')),
 PRIMARY KEY(match_id,player_tag)
);
CREATE TABLE IF NOT EXISTS CrawlQueue (tag TEXT PRIMARY KEY, priority INTEGER NOT NULL DEFAULT 2,
 fetched INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS CrawlClubs (tag TEXT PRIMARY KEY, fetched INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS CrawlErrors (kind TEXT, identifier TEXT, error TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP);
"""

def load_env_file():
    """Load a nearby .env without overwriting existing environment variables."""
    env_path = Path(__file__).resolve().parent / '.env'
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        name, value = line.split('=', 1)
        name = name.strip()
        if name not in ('BRAWL_STARS_API_KEY', 'BRAWL_API_KEY'):
            continue
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(name, value)


def tag_path(tag):
    return quote(tag if tag.startswith('#') else '#' + tag, safe='')


class Api:
    def __init__(self, key, delay, jitter):
        self.session = requests.Session()
        self.session.headers.update({'Authorization': f'Bearer {key}', 'Accept': 'application/json'})
        self.delay = delay
        self.jitter = jitter
        self.last = 0.0
        self.calls = 0

    def get(self, path, params=None):
        for attempt in range(6):
            remaining = self.delay + random.uniform(0, self.jitter) - (time.monotonic() - self.last)
            if remaining > 0:
                time.sleep(remaining)
            self.last = time.monotonic()
            try:
                r = self.session.get(BASE + path, params=params, timeout=20)
            except requests.RequestException as exc:
                if attempt == 5:
                    raise RuntimeError(str(exc)) from exc
                time.sleep(min(60, 2 ** attempt + random.random()))
                continue
            self.calls += 1
            if r.status_code == 429 or 500 <= r.status_code < 600:
                if attempt == 5:
                    raise RuntimeError(f'API {r.status_code}: {r.text[:160]}')
                retry = r.headers.get('Retry-After')
                try:
                    pause = float(retry)
                except (ValueError, TypeError):
                    pause = min(120, 2 ** (attempt + 2))
                print(f'HTTP {r.status_code}; cooling down {pause:.1f}s', flush=True)
                time.sleep(max(1, pause) + random.random())
                continue
            if r.status_code in (401, 403):
                raise RuntimeError(f'API {r.status_code}: check key and authorized public IP: {r.text[:160]}')
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.json()
        raise RuntimeError('Retry limit exceeded')


def queue_player(db, tag, priority=2):
    if tag:
        db.execute('INSERT OR IGNORE INTO CrawlQueue(tag,priority) VALUES (?,?)', (tag, priority))


def stub_player(db, tag, name=None):
    if tag:
        db.execute('INSERT OR IGNORE INTO Players(player_tag,player_name) VALUES (?,?)', (tag, name or tag))


def stub_brawler(db, brawler):
    if not isinstance(brawler, dict) or brawler.get('id') is None:
        return None
    bid = int(brawler['id'])
    db.execute('INSERT OR IGNORE INTO Brawlers(brawler_id,brawler_name) VALUES (?,?)',
               (bid, brawler.get('name') or f'Brawler {bid}'))
    return bid


def upsert_club(db, club):
    if not club or not club.get('tag'):
        return
    typ = club.get('type')
    if typ not in ('open', 'inviteOnly', 'closed'):
        typ = 'closed'
    db.execute('''INSERT INTO Clubs VALUES (?,?,?,?,?)
     ON CONFLICT(club_tag) DO UPDATE SET club_name=excluded.club_name,
     club_type=excluded.club_type,required_trophies=excluded.required_trophies,
     total_trophies=excluded.total_trophies''',
     (club['tag'], club.get('name') or club['tag'], typ,
      max(0, club.get('requiredTrophies') or 0), max(0, club.get('trophies') or 0)))


def upsert_player(db, player):
    tag = player['tag']
    club = player.get('club') or {}
    club_tag = club.get('tag')
    role = player.get('role')
    # Club membership is discoverable even when the player response omits
    # the member's role. Always queue the club for enrichment.
    if club_tag:
        upsert_club(db, club)
        db.execute('INSERT OR IGNORE INTO CrawlClubs(tag) VALUES (?)', (club_tag,))
    if club_tag and role not in ('president','vicePresident','senior','member'):
        prior = db.execute('SELECT club_tag,club_role FROM Players WHERE player_tag=?',(tag,)).fetchone()
        if prior and prior[0] == club_tag:
            role = prior[1]
    if not (club_tag and role in ('president','vicePresident','senior','member')):
        club_tag, role = None, None
    stub_player(db, tag, player.get('name'))
    db.execute('''UPDATE Players SET player_name=?,trophies=?,three_vs_three_victories=?,
      ranked_elo=?,club_tag=?,club_role=? WHERE player_tag=?''',
      (player.get('name') or tag, max(0, player.get('trophies') or 0),
       max(0, player.get('3vs3Victories') or 0),
       player.get('rankedElo') if isinstance(player.get('rankedElo'), int) else None,
       club_tag, role, tag))
    for b in player.get('brawlers', []):
        bid = stub_brawler(db, b)
        if bid is None:
            continue
        power = b.get('power') or 1
        if not 1 <= power <= 11:
            continue
        prestige = b.get('prestigeLevel')
        streak = b.get('currentWinStreak')
        db.execute('''INSERT INTO PlayerBrawlers VALUES (?,?,?,?,?,?)
          ON CONFLICT(player_tag,brawler_id) DO UPDATE SET power_level=excluded.power_level,
          trophies=excluded.trophies,prestige_level=excluded.prestige_level,
          current_win_streak=excluded.current_win_streak''',
          (tag,bid,power,max(0,b.get('trophies') or 0),prestige,streak))


def map_id_for(db, battle):
    event = battle.get('event') or {}
    b = battle.get('battle') or {}
    name = event.get('map')
    mode = event.get('mode') or b.get('mode')
    if not name or not mode:
        return None
    db.execute('INSERT OR IGNORE INTO GameModes(mode_name) VALUES (?)', (mode,))
    mid = db.execute('SELECT mode_id FROM GameModes WHERE mode_name=?', (mode,)).fetchone()[0]
    db.execute('INSERT OR IGNORE INTO Maps(map_name,mode_id,is_official) VALUES (?,?,NULL)', (name,mid))
    return db.execute('SELECT map_id FROM Maps WHERE map_name=? AND mode_id=?', (name,mid)).fetchone()[0]


def save_battle(db, entry):
    b = entry.get('battle') or {}
    teams = b.get('teams')
    if (not isinstance(teams,list) or len(teams)!=2 or
        not all(isinstance(t,list) and len(t)==3 for t in teams)):
        return False
    result = b.get('result')
    if result not in ('victory','defeat','draw'):
        return False
    map_id = map_id_for(db, entry)
    if map_id is None or not entry.get('battleTime'):
        return False
    members = [(tidx+1,p) for tidx,team in enumerate(teams) for p in team]
    if any(not p.get('tag') or not isinstance(p.get('brawler'),dict) or
           p['brawler'].get('id') is None for _,p in members):
        return False
    tags = [p['tag'] for _,p in members]
    if len(set(tags))!=6:
        return False
    # The API lacks a canonical match ID. This is a best-effort fingerprint.
    fp_data = [entry['battleTime'],str(map_id),b.get('type') or '',
               sorted(sorted(p['tag'] for p in team) for team in teams)]
    fingerprint = hashlib.sha256(json.dumps(fp_data,sort_keys=True).encode()).hexdigest()
    db.execute('''INSERT OR IGNORE INTO Matches(map_id,battle_time,battle_type,duration,fingerprint)
                 VALUES (?,?,?,?,?)''', (map_id,entry['battleTime'],b.get('type') or 'unknown',
                 b.get('duration'),fingerprint))
    match_id = db.execute('SELECT match_id FROM Matches WHERE fingerprint=?',(fingerprint,)).fetchone()[0]
    # The reported result belongs to the fetched player; winner-side can be
    # identified only when a star player is *not* used as a winner proxy.
    # The caller annotates the owner tag so we can locate their team.
    owner = entry.get('_owner')
    owner_team = next((idx for idx,p in members if p['tag']==owner),None)
    if owner_team is None:
        return False
    for idx,p in members:
        stub_player(db,p['tag'],p.get('name'))
        queue_player(db,p['tag'])
        bid = stub_brawler(db,p['brawler'])
        participant_result = ('draw' if result=='draw' else
                              result if idx==owner_team else
                              'defeat' if result=='victory' else 'victory')
        db.execute('''INSERT OR IGNORE INTO MatchParticipants
                     (match_id,player_tag,brawler_id,team_number,result) VALUES (?,?,?,?,?)''',
                   (match_id,p['tag'],bid,idx,participant_result))
    return True


def log_error(db, kind, identifier, exc):
    db.execute('INSERT INTO CrawlErrors(kind,identifier,error) VALUES (?,?,?)',
               (kind,identifier,str(exc)[:500]))
    print(f'Warning {kind} {identifier}: {exc}',file=sys.stderr,flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='brawl_stars.sqlite')
    p.add_argument('--players',type=int,default=1000,help='Maximum full player profiles')
    p.add_argument('--delay',type=float,default=.25,help='Minimum seconds between requests')
    p.add_argument('--jitter',type=float,default=.10,help='Additional random delay in seconds')
    p.add_argument('--seed-count',type=int,default=200)
    p.add_argument('--skip-clubs',action='store_true')
    args = p.parse_args()
    if args.players < 1 or args.delay < .2 or args.jitter < 0:
        p.error('Require --players >= 1, --delay >= 0.2, --jitter >= 0')
    load_env_file()
    key = os.environ.get('BRAWL_STARS_API_KEY') or os.environ.get('BRAWL_API_KEY')
    if not key:
        p.error('Set BRAWL_STARS_API_KEY in the environment (never paste it in chat)')
    db = sqlite3.connect(args.db)
    schema_path = Path(__file__).resolve().parent / 'schema.sql'
    db.executescript(schema_path.read_text(encoding='utf-8') if schema_path.exists() else SCHEMA)
    db.commit()
    api = Api(key,args.delay,args.jitter)
    try:
        existing = db.execute('SELECT COUNT(*) FROM CrawlQueue').fetchone()[0]
        if existing == 0:
            rankings = api.get('/rankings/global/players', {'limit': min(200,args.seed_count)})
            for pinfo in (rankings or {}).get('items',[]):
                queue_player(db,pinfo.get('tag'),0)
            db.commit()
        brawlers = api.get('/brawlers')
        for b in (brawlers or {}).get('items',[]):
            stub_brawler(db,b)
        db.commit()
        while True:
            done = db.execute('SELECT COUNT(*) FROM CrawlQueue WHERE fetched=1').fetchone()[0]
            if done >= args.players:
                break
            row = db.execute('''SELECT tag FROM CrawlQueue WHERE fetched=0
                   ORDER BY priority, rowid LIMIT 1''').fetchone()
            if not row:
                break
            tag = row[0]
            try:
                profile = api.get('/players/'+tag_path(tag))
                if profile:
                    upsert_player(db,profile)
                    club_tag = (profile.get('club') or {}).get('tag')
                    if club_tag and not args.skip_clubs:
                        club_row = db.execute('SELECT fetched FROM CrawlClubs WHERE tag=?',(club_tag,)).fetchone()
                        if club_row and not club_row[0]:
                            try:
                                club = api.get('/clubs/'+tag_path(club_tag))
                                if club:
                                    upsert_club(db,club)
                                members = api.get('/clubs/'+tag_path(club_tag)+'/members')
                                for m in (members or {}).get('items',[]):
                                    stub_player(db,m.get('tag'),m.get('name'))
                                    queue_player(db,m.get('tag'),1)
                                    role = m.get('role')
                                    if m.get('tag') and role in ('president','vicePresident','senior','member'):
                                        db.execute('UPDATE Players SET club_tag=?,club_role=? WHERE player_tag=?',
                                                   (club_tag,role,m['tag']))
                                db.execute('UPDATE CrawlClubs SET fetched=1 WHERE tag=?',(club_tag,))
                            except Exception as exc:
                                if 'API 403' in str(exc) or 'API 401' in str(exc):
                                    raise
                                log_error(db,'club',club_tag,exc)
                    battlelog = api.get('/players/'+tag_path(tag)+'/battlelog')
                    for battle in (battlelog or {}).get('items',[]):
                        battle['_owner'] = tag
                        save_battle(db,battle)
            except Exception as exc:
                if 'API 403' in str(exc) or 'API 401' in str(exc):
                    db.commit()
                    raise
                log_error(db,'player',tag,exc)
            db.execute('UPDATE CrawlQueue SET fetched=1 WHERE tag=?',(tag,))
            db.commit()
            if (done+1)%25 == 0:
                matches = db.execute('SELECT COUNT(*) FROM Matches').fetchone()[0]
                print(f'Processed {done+1}/{args.players} profiles; {matches} matches; {api.calls} requests',flush=True)
    finally:
        db.commit()
        for table in ('Clubs','Players','Brawlers','GameModes','Maps','Matches','PlayerBrawlers','MatchParticipants'):
            print(f'{table}: {db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]}')
        db.close()


if __name__ == '__main__':
    main()



