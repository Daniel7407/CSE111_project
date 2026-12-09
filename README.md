# Brawl Stars Analytics: CSE 111 Checkpoint 3

A web frontend for `Checkpoint2-dbase.sqlite3`, built around the 31 statements in
`Checkpoint2-script.sql`.

## Run

```
python app.py
```

This opens http://localhost:8000. Requires Python 3.8+ and nothing else (standard library only).
Options: `--port 9000`, `--no-browser`.

## Pages

| Page | What it shows | Statements used |
|---|---|---|
| Dashboard | Totals, matches by mode, most-played brawlers, class popularity, top players and clubs | 16, 30–31 + supplementary |
| Brawlers | Gallery of all 111 brawlers with portraits, filter by class, search, sort | 02 (class filter), 05 (search) |
| Brawler page | Win rate, best maps, games by mode, top owners, same-class brawlers | 02 + view from 30 |
| Maps | Map cards by game mode with the most-used brawler(s) | 03 (mode filter), 26 (top picks) |
| Map page | Most-used brawlers, best win rates, battle types, players who won here and elsewhere | 13, 23 + view from 30 |
| Player page | Profile, performance by mode, recent matches, top brawlers | 01, 11, 12, 29 |
| Club page | Club stats, member win rates, promotion shortlist, below-average members, roster | 04, 06, 14, 15, 25 |
| SQL Statements | All 31 statements with editable inputs, highlighted SQL and results | 01–31 |

Every panel is labelled with the statement behind it (click it to open that statement), or has an
**SQL** button showing the supplementary read-only query it uses.

## Files

| File | Purpose |
|---|---|
| `Checkpoint2-dbase.sqlite3` | The database |
| `Checkpoint2-script.sql` | Checkpoint 2 SQL script (31 statements) |
| `queries.py` | The 31 statements with `:named` parameters, plus the supplementary queries (`EXPLORE`) |
| `app.py` | Web server and JSON API (`/api/meta`, `/api/queries`, `/api/run`, `/api/explore`) |
| `static/` | Frontend (`index.html`, `style.css`, `app.js`) |

## Live Import (official Brawl Stars API)

The **Live Import** tab, or **Pull latest battles** on any player page, fetches a player's profile
and latest battle log (about 25 battles) from https://api.brawlstars.com and saves new data:

- The player row (trophies, 3v3 victories, club and role) and all their brawlers (`PlayerBrawlers`).
- Each new **3v3** battle becomes one `Matches` row and six `MatchParticipants` rows. The
  player's team gets the battle result and the other team gets the opposite.
- Missing participants, their clubs, and any new maps, game modes or brawlers are added first, so
  every foreign key holds. Everything runs in one transaction, and *Dry run* rolls it back.
- Battles already stored (same player, same `battle_time`) are skipped, so re-importing is safe.
  Showdown and Duels battles are skipped because `team_number` must be 1 or 2.
- `ranked_elo` isn't provided by the official API, so existing values are kept.

**Setup:** create a key at https://developer.brawlstars.com and list your computer's public IP on
it. Then copy `.env.example` to `.env` and set `BRAWL_STARS_API_KEY=` to the key. A real
environment variable with the same name overrides `.env`.

The key can only be changed on the server. The website shows whether a key is set, but there is
no way to view or change it from the browser. Edits to `.env` apply on the next import, with no
restart needed. `.env` is listed in `.gitignore`, so don't commit or share it.

The import logic lives in `brawl_api.py`.

## Notes

- **Write statements (07–10, 20, 30):** in **Preview** mode (the default) they run inside a
  transaction, show a before/after table, then roll back. **Commit** mode saves the changes.
  Foreign keys are enforced.
- **Statement 23** uses `WITH other_map AS MATERIALIZED (...)` in the app. Without it, SQLite
  re-evaluates the CTE for every row (about 60 s). With it, the query takes about 0.1 s and
  returns identical results.
- Brawler portraits load from the Brawlify CDN using the database's `brawler_id` values (the
  game's own IDs). Without internet access, coloured initials are shown instead. Map visuals are
  styled by game mode, because the `Maps` table uses its own IDs rather than the game's map IDs.
- This is a class project, not affiliated with or endorsed by Supercell.
