
#!/usr/bin/env python3
"""Resume-safe enrichment of existing Players and Clubs in a Brawl Stars SQLite DB.

No new battle logs are fetched. Existing match and participant rows are untouched.
"""
import argparse
import sqlite3
import sys
import time

from collect_brawl import Api, load_env_file, tag_path
import os


SETUP = """
CREATE TABLE IF NOT EXISTS EnrichmentProgress (
    kind TEXT NOT NULL CHECK(kind IN ('player','club')),
    tag TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('done','missing','error')),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(kind, tag)
);
CREATE TABLE IF NOT EXISTS EnrichmentErrors (
    kind TEXT NOT NULL, tag TEXT NOT NULL, message TEXT NOT NULL,
    occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
ROLES = {'president', 'vicePresident', 'senior', 'member'}
TYPES = {'open', 'inviteOnly', 'closed'}


def mark(db, kind, tag, status):
    db.execute("""INSERT INTO EnrichmentProgress(kind,tag,status) VALUES (?,?,?)
        ON CONFLICT(kind,tag) DO UPDATE SET status=excluded.status,
        updated_at=CURRENT_TIMESTAMP""", (kind,tag,status))


def log_failure(db, kind, tag, exc):
    message = str(exc)[:400]
    db.execute('INSERT INTO EnrichmentErrors(kind,tag,message) VALUES (?,?,?)',
               (kind,tag,message))
    mark(db,kind,tag,'error')
    print(f'Warning {kind} {tag}: {message}',file=sys.stderr,flush=True)


def upsert_full_club(db, club):
    tag = club['tag']
    typ = club.get('type')
    # Never turn missing API fields into fake zeros or a fake 'closed' type.
    if typ not in TYPES:
        raise ValueError(f'Full club response lacks valid type for {tag}')
    trophies = club.get('trophies')
    required = club.get('requiredTrophies')
    if not isinstance(trophies,int) or not isinstance(required,int):
        raise ValueError(f'Full club response lacks trophy counts for {tag}')
    db.execute("""INSERT INTO Clubs(club_tag,club_name,club_type,required_trophies,total_trophies)
      VALUES (?,?,?,?,?)
      ON CONFLICT(club_tag) DO UPDATE SET
        club_name=excluded.club_name,club_type=excluded.club_type,
        required_trophies=excluded.required_trophies,
        total_trophies=excluded.total_trophies""",
        (tag,club.get('name') or tag,typ,required,trophies))


def update_club_roles(db, club_tag, members):
    for member in members:
        tag = member.get('tag')
        role = member.get('role')
        if tag and role in ROLES:
            # Change roles only for players already in the existing dataset.
            db.execute('UPDATE Players SET club_tag=?,club_role=? WHERE player_tag=?',
                       (club_tag,role,tag))


def upsert_full_player(db, player):
    tag = player['tag']
    trophies = player.get('trophies')
    victories = player.get('3vs3Victories')
    if not isinstance(trophies,int) or not isinstance(victories,int):
        raise ValueError(f'Full player response lacks trophy/victory counts for {tag}')
    club = player.get('club') or {}
    club_tag = club.get('tag')
    if club_tag:
        # Leave existing full club statistics intact. A minimal reference may
        # insert a stub, but must never overwrite a complete club row.
        db.execute('''INSERT OR IGNORE INTO Clubs
            (club_tag,club_name,club_type,required_trophies,total_trophies)
            VALUES (?,?,?,0,0)''',(club_tag,club.get('name') or club_tag,'closed'))
    prior = db.execute('SELECT club_tag,club_role FROM Players WHERE player_tag=?',(tag,)).fetchone()
    role = player.get('role')
    if role not in ROLES:
        role = prior[1] if prior and prior[0]==club_tag else None
    # A club role may be absent. Keep both FK columns NULL until the club's
    # member response gives us a verified role, as required by the schema.
    if role not in ROLES:
        club_for_row,role = None,None
    else:
        club_for_row = club_tag
    ranked = player.get('rankedElo')
    if not isinstance(ranked,int):
        ranked = None
    db.execute('''UPDATE Players SET player_name=?,trophies=?,
        three_vs_three_victories=?,ranked_elo=?,club_tag=?,club_role=?
        WHERE player_tag=?''',
        (player.get('name') or tag,trophies,victories,ranked,club_for_row,role,tag))


def pending_tags(db,kind,refresh_existing=False):
    table,column = ('Players','player_tag') if kind=='player' else ('Clubs','club_tag')
    # The original collector marked every attempted profile as fetched, even
    # after some errors. Require saved owned-brawler data too before skipping.
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    skip_collected = ''
    if kind=='player' and not refresh_existing and {'CrawlQueue','PlayerBrawlers'} <= tables:
        skip_collected = '''AND NOT EXISTS (
            SELECT 1 FROM CrawlQueue cq
            WHERE cq.tag=t.player_tag AND cq.fetched=1
              AND EXISTS (SELECT 1 FROM PlayerBrawlers pb
                          WHERE pb.player_tag=t.player_tag)
        )'''
    return [row[0] for row in db.execute(f'''SELECT t.{column} FROM {table} t
      LEFT JOIN EnrichmentProgress p ON p.kind=? AND p.tag=t.{column}
      WHERE (p.tag IS NULL OR p.status='error') {skip_collected}
      ORDER BY CASE WHEN p.status='error' THEN 1 ELSE 0 END,t.rowid''',
      (kind,)).fetchall()]


def process(db,api,kind,limit,refresh_existing=False):
    done = 0
    tags = pending_tags(db,kind,refresh_existing)
    if limit is not None:
        tags = tags[:limit]
    for tag in tags:
        try:
            if kind=='player':
                data = api.get('/players/'+tag_path(tag))
                if data is not None:
                    upsert_full_player(db,data)
            else:
                data = api.get('/clubs/'+tag_path(tag))
                if data is not None:
                    upsert_full_club(db,data)
                    members = data.get('members')
                    if not isinstance(members,list):
                        response = api.get('/clubs/'+tag_path(tag)+'/members')
                        members = (response or {}).get('items',[])
                    update_club_roles(db,tag,members)
            mark(db,kind,tag,'done' if data else 'missing')
        except Exception as exc:
            if 'API 403' in str(exc) or 'API 401' in str(exc):
                db.commit()
                raise
            log_failure(db,kind,tag,exc)
        db.commit()
        done += 1
        if done % 100 == 0:
            print(f'{kind}: processed {done} this run; {api.calls} total API requests',flush=True)
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',default='brawl_stars.sqlite')
    parser.add_argument('--players-only',action='store_true')
    parser.add_argument('--clubs-only',action='store_true')
    parser.add_argument('--max-players',type=int,default=None)
    parser.add_argument('--max-clubs',type=int,default=None)
    parser.add_argument('--refresh-existing',action='store_true',
                        help='Also re-fetch profiles already collected by the original script')
    parser.add_argument('--delay',type=float,default=.25)
    parser.add_argument('--jitter',type=float,default=.10)
    args = parser.parse_args()
    if args.players_only and args.clubs_only:
        parser.error('--players-only and --clubs-only are mutually exclusive')
    if args.delay < .2 or args.jitter < 0:
        parser.error('Require --delay >= 0.2 and --jitter >= 0')
    load_env_file()
    key = os.getenv('BRAWL_STARS_API_KEY') or os.getenv('BRAWL_API_KEY')
    if not key:
        parser.error('Add BRAWL_STARS_API_KEY to .env in the script directory')
    db = sqlite3.connect(args.db)
    db.execute('PRAGMA foreign_keys=ON')
    required = {'Players','Clubs'}
    actual = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not required.issubset(actual):
        parser.error('Database lacks Players or Clubs; check --db path')
    db.executescript(SETUP)
    api = Api(key,args.delay,args.jitter)
    started=time.monotonic()
    try:
        # First repair the known club rows. Then enrich player profiles and
        # finally repair any additional clubs discovered from those profiles.
        if not args.players_only:
            process(db,api,'club',args.max_clubs)
        if not args.clubs_only:
            process(db,api,'player',args.max_players,args.refresh_existing)
            if not args.players_only:
                process(db,api,'club',args.max_clubs)
        print(f'Finished in {(time.monotonic()-started)/60:.1f} min, {api.calls} requests')
        for kind in ('player','club'):
            print(kind,dict(db.execute('SELECT status,COUNT(*) FROM EnrichmentProgress WHERE kind=? GROUP BY status',(kind,)).fetchall()))
        print('Foreign-key issues:',len(db.execute('PRAGMA foreign_key_check').fetchall()))
    finally:
        db.commit()
        db.close()


if __name__=='__main__':
    main()



