"""
CSE 111 Checkpoint 3 - Brawl Stars Analytics frontend.

Runs the 31 Checkpoint 2 statements against Checkpoint2-dbase.sqlite3 through a
small web app. Uses only the Python standard library.

    python app.py            -> http://localhost:8000
    python app.py --port 9000 --no-browser
"""

import argparse
import json
import sqlite3
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from queries import QUERIES, QUERIES_BY_ID, SECTIONS, DEFAULT_CLUB, EXPLORE
import brawl_api

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "Checkpoint2-dbase.sqlite3"
STATIC = BASE / "static"
MAX_ROWS = 1000  # rows sent to the browser per result


def connect():
    conn = sqlite3.connect(DB_PATH, isolation_level=None)  # manual transactions
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def fetch(conn, sql, params=None):
    cur = conn.execute(sql, params or {})
    cols = [d[0] for d in cur.description] if cur.description else []
    rows = cur.fetchmany(MAX_ROWS + 1)
    truncated = len(rows) > MAX_ROWS
    return {"columns": cols, "rows": [list(r) for r in rows[:MAX_ROWS]], "truncated": truncated}


def load_meta():
    conn = connect()
    try:
        one = lambda sql: [r[0] for r in conn.execute(sql)]
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ["Players", "Clubs", "Brawlers", "GameModes", "Maps",
                            "Matches", "MatchParticipants", "PlayerBrawlers"]}
        return {
            "database": DB_PATH.name,
            "counts": counts,
            "brawlers": [list(r) for r in conn.execute(
                "SELECT brawler_id, brawler_name, archetype FROM Brawlers ORDER BY brawler_name")],
            "maps": [list(r) for r in conn.execute(
                """SELECT ma.map_id, ma.map_name, gm.mode_name FROM Maps ma
                   JOIN GameModes gm ON ma.mode_id = gm.mode_id ORDER BY ma.map_name""")],
            "options": {
                "archetypes": one("SELECT DISTINCT archetype FROM Brawlers WHERE archetype IS NOT NULL ORDER BY 1"),
                "modes": [{"value": r[0], "label": f"{r[0]} - {r[1]}"}
                          for r in conn.execute("SELECT mode_id, mode_name FROM GameModes ORDER BY mode_id")],
                "mode_names": one("SELECT mode_name FROM GameModes ORDER BY mode_id"),
                "map_names": one("SELECT DISTINCT map_name FROM Maps ORDER BY map_name"),
                "club_types": one("SELECT DISTINCT club_type FROM Clubs ORDER BY 1"),
                "roles": ["member", "senior", "vicePresident", "president"],
                # suggestions for free-text inputs
                "player_tags": [{"value": r[0], "label": r[1]} for r in conn.execute(
                    "SELECT player_tag, player_name FROM Players WHERE club_tag = ? ORDER BY trophies DESC",
                    (DEFAULT_CLUB,))],
                "club_tags": [{"value": r[0], "label": r[1]} for r in conn.execute(
                    """SELECT c.club_tag, c.club_name FROM Clubs c JOIN Players p ON p.club_tag = c.club_tag
                       GROUP BY c.club_tag ORDER BY COUNT(*) DESC, c.club_tag LIMIT 200""")],
            },
        }
    finally:
        conn.close()


def coerce(query, raw):
    params = {}
    for spec in query["params"]:
        val = raw.get(spec["name"], spec["default"])
        if spec["type"] == "number" or isinstance(spec["default"], int):
            try:
                val = int(val)
            except (TypeError, ValueError):
                raise ValueError(f"{spec['label']} must be a whole number")
            if spec.get("min") is not None and val < spec["min"]:
                raise ValueError(f"{spec['label']} must be at least {spec['min']}")
        else:
            val = "" if val is None else str(val).strip()
        params[spec["name"]] = val
    return params


def run_explore(key, raw_params):
    query = EXPLORE[key]
    params = coerce(query, raw_params)
    conn = connect()
    try:
        conn.execute("PRAGMA query_only = ON")  # explore queries can never write
        t0 = time.perf_counter()
        result = fetch(conn, query["sql"], params)
        result.update(key=key, params=params, sql=query["sql"],
                      ms=round((time.perf_counter() - t0) * 1000, 1))
        return result
    finally:
        conn.close()


IMPORT_LOCK = threading.Lock()  # one live import at a time


def run_import(raw_tag, commit):
    key, _ = brawl_api.get_key()
    if not key:
        raise brawl_api.ApiError("No API key configured. Add BRAWL_STARS_API_KEY to the .env file next to app.py.")
    if not IMPORT_LOCK.acquire(blocking=False):
        raise brawl_api.ApiError("Another import is already running. Try again in a moment.")
    conn = connect()
    try:
        t0 = time.perf_counter()
        conn.execute("BEGIN")
        try:
            result = brawl_api.import_player(conn, raw_tag, brawl_api.make_fetcher(key))
            ids = result["match_ids"]
            if ids:
                ph = ", ".join("?" * len(ids))
                result["matches"] = fetch(conn, f"""
                    SELECT m.match_id, m.battle_time, m.battle_type, ma.map_name, gm.mode_name,
                           b.brawler_name, mp.result, m.duration
                    FROM Matches m
                    JOIN Maps ma ON m.map_id = ma.map_id
                    JOIN GameModes gm ON ma.mode_id = gm.mode_id
                    JOIN MatchParticipants mp ON mp.match_id = m.match_id AND mp.player_tag = ?
                    JOIN Brawlers b ON mp.brawler_id = b.brawler_id
                    WHERE m.match_id IN ({ph})
                    ORDER BY m.battle_time DESC""", [result["player_tag"], *ids])
            conn.execute("COMMIT" if commit else "ROLLBACK")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        result.update(committed=commit, seconds=round(time.perf_counter() - t0, 1))
        return result
    finally:
        conn.close()
        IMPORT_LOCK.release()


def run_query(qid, raw_params, commit):
    query = QUERIES_BY_ID[qid]
    params = coerce(query, raw_params)
    conn = connect()
    result = {"id": qid, "params": params, "kind": query["kind"]}
    try:
        if query["kind"] == "read":
            t0 = time.perf_counter()
            result.update(fetch(conn, query["sql"], params))
            result["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            return result

        # write / ddl: run inside a transaction; roll back unless committing
        watch = query.get("watch")
        conn.execute("BEGIN")
        try:
            if watch:
                before = fetch(conn, watch["before"], params)
                result["before"] = before
            t0 = time.perf_counter()
            cur = conn.execute(query["sql"], params)
            result["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            result["changes"] = cur.rowcount if cur.rowcount >= 0 else 0
            if watch:
                keys = [r[0] for r in before["rows"]]
                if watch.get("key") and params[watch["key"]] not in keys:
                    keys.append(params[watch["key"]])
                if keys:
                    ph = ", ".join(f":k{i}" for i in range(len(keys)))
                    result["after"] = fetch(conn, watch["after"].format(keys=ph),
                                            {f"k{i}": k for i, k in enumerate(keys)})
                else:
                    result["after"] = {"columns": before["columns"], "rows": [], "truncated": False}
            conn.execute("COMMIT" if commit else "ROLLBACK")
            result["committed"] = commit
        except Exception:
            conn.execute("ROLLBACK")
            raise
        return result
    finally:
        conn.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # keep the console quiet

    def send_json(self, obj, status=200):
        body = json.dumps(obj, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/meta":
            return self.send_json(load_meta())
        if self.path == "/api/import/status":
            key, source = brawl_api.get_key()
            return self.send_json({"configured": bool(key), "source": source})
        if self.path == "/api/queries":
            return self.send_json({"sections": SECTIONS, "queries": [
                {k: q[k] for k in ("id", "section", "kind", "title", "explanation", "params", "sql")}
                for q in QUERIES]})
        name = "index.html" if self.path in ("/", "/index.html") else self.path.lstrip("/")
        file = (STATIC / name).resolve()
        if STATIC.resolve() not in file.parents or not file.is_file():
            return self.send_error(404)
        ctype = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}.get(file.suffix, "application/octet-stream")
        data = file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path not in ("/api/run", "/api/explore", "/api/import"):
            return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/import":
                return self.send_json(run_import(body.get("player_tag"), bool(body.get("commit", True))))
            if self.path == "/api/explore":
                key = str(body.get("key"))
                if key not in EXPLORE:
                    return self.send_json({"error": f"Unknown query {key}"}, 404)
                return self.send_json(run_explore(key, body.get("params", {})))
            qid = int(body.get("id"))
            if qid not in QUERIES_BY_ID:
                return self.send_json({"error": f"Unknown statement {qid}"}, 404)
            return self.send_json(run_query(qid, body.get("params", {}), bool(body.get("commit"))))
        except brawl_api.ApiError as e:
            return self.send_json({"error": str(e)}, 400)
        except (ValueError, sqlite3.Error) as e:
            return self.send_json({"error": f"{type(e).__name__}: {e}"}, 400)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://localhost:{args.port}"
    print(f"Brawl Stars Analytics running at {url}  (database: {DB_PATH.name})")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
