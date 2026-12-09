"""
The 31 statements from Checkpoint2-script.sql, rewritten with named parameters
(:name) in place of the hard-coded literals so the frontend can supply values.
The SQL structure of every statement matches the Checkpoint 2 script exactly.

kind:
  read  - SELECT / WITH query, returns rows
  write - INSERT / UPDATE / DELETE; "watch" shows the affected rows before/after
  ddl   - schema statement (CREATE VIEW)
"""

DEFAULT_PLAYER = "#Q2JU8GRVJ"
DEFAULT_CLUB = "#82JL08JUP"

SECTIONS = {
    1: "Simple",
    2: "Intermediate",
    3: "Complex",
}


def p(name, label, type="text", default=None, options=None, min=None):
    d = {"name": name, "label": label, "type": type, "default": default}
    if options is not None:
        d["options"] = options  # list of values, or a meta key such as "archetypes"
    if min is not None:
        d["min"] = min
    return d


PLAYER_WATCH_BEFORE = """SELECT player_tag, player_name, trophies, ranked_elo, club_tag, club_role
FROM Players WHERE player_tag = :player_tag"""
PLAYER_WATCH_AFTER = """SELECT player_tag, player_name, trophies, ranked_elo, club_tag, club_role
FROM Players WHERE player_tag IN ({keys})"""

QUERIES = [
    # ------------------------------------------------------------------ SIMPLE
    {
        "id": 1, "section": 1, "kind": "read",
        "title": "Search Player Profile",
        "explanation": "Look up the selected player's trophies, victories, ranked ELO, and club role.",
        "params": [p("player_tag", "Player tag", default=DEFAULT_PLAYER, options="player_tags")],
        "sql": """SELECT player_tag, player_name, trophies,
       three_vs_three_victories, ranked_elo, club_role
FROM Players
WHERE player_tag = :player_tag;""",
    },
    {
        "id": 2, "section": 1, "kind": "read",
        "title": "Find Brawlers by Class",
        "explanation": "List brawlers of the selected class in alphabetical order.",
        "params": [p("archetype", "Class", "select", "Assassin", "archetypes")],
        "sql": """SELECT brawler_id, brawler_name, archetype
FROM Brawlers
WHERE archetype = :archetype
ORDER BY brawler_name;""",
    },
    {
        "id": 3, "section": 1, "kind": "read",
        "title": "Find Maps for a Game Mode",
        "explanation": "List the maps assigned to the selected game mode (mode 4 is Brawl Ball).",
        "params": [p("mode_id", "Game mode", "select", 4, "modes")],
        "sql": """SELECT map_id, map_name, mode_id
FROM Maps
WHERE mode_id = :mode_id
ORDER BY map_name;""",
    },
    {
        "id": 4, "section": 1, "kind": "read",
        "title": "Review Club Roster",
        "explanation": "List members of the selected club, starting with the highest trophy totals.",
        "params": [p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags")],
        "sql": """SELECT player_tag, player_name, club_role, trophies, ranked_elo
FROM Players
WHERE club_tag = :club_tag
ORDER BY trophies DESC;""",
    },
    {
        "id": 5, "section": 1, "kind": "read",
        "title": "Search Brawlers by Partial Name",
        "explanation": "Find brawlers whose names contain the search text.",
        "params": [p("name_part", "Name contains", default="col")],
        "sql": """SELECT brawler_id, brawler_name, archetype
FROM Brawlers
WHERE brawler_name LIKE '%' || :name_part || '%'
ORDER BY brawler_name;""",
    },
    {
        "id": 6, "section": 1, "kind": "read",
        "title": "Summarize Club Member Statistics",
        "explanation": "Count the selected club's members and calculate average trophies and ranked ELO.",
        "params": [p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags")],
        "sql": """SELECT COUNT(*) AS total_members,
       ROUND(AVG(trophies), 0) AS average_trophies,
       ROUND(AVG(ranked_elo), 0) AS average_ranked_elo
FROM Players
WHERE club_tag = :club_tag;""",
    },
    {
        "id": 7, "section": 1, "kind": "write",
        "title": "Remove a Member from the Club",
        "explanation": "Clear the selected player's club affiliation and role while retaining their profile.",
        "params": [
            p("player_tag", "Player tag", default="#88Q0CPQC", options="player_tags"),
            p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags"),
        ],
        "sql": """UPDATE Players
SET club_tag = NULL, club_role = NULL
WHERE player_tag = :player_tag
  AND club_tag = :club_tag;""",
        "watch": {"before": PLAYER_WATCH_BEFORE, "after": PLAYER_WATCH_AFTER, "key": "player_tag"},
    },
    {
        "id": 8, "section": 1, "kind": "write",
        "title": "Add a New Club Member",
        "explanation": "Insert a fictional recruit and assign them to the selected club.",
        "params": [
            p("player_tag", "New player tag", default="#CHECKPOINT2_DEMO"),
            p("player_name", "Player name", default="Checkpoint 2 Demo Recruit"),
            p("trophies", "Trophies", "number", 170000, min=0),
            p("victories", "3v3 victories", "number", 15000, min=0),
            p("ranked_elo", "Ranked ELO", "number", 5000, min=0),
            p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags"),
            p("club_role", "Club role", "select", "member", "roles"),
        ],
        "sql": """INSERT INTO Players (
    player_tag, player_name, trophies, three_vs_three_victories,
    ranked_elo, club_tag, club_role
)
VALUES (:player_tag, :player_name,
        :trophies, :victories, :ranked_elo, :club_tag, :club_role);""",
        "watch": {"before": PLAYER_WATCH_BEFORE, "after": PLAYER_WATCH_AFTER, "key": "player_tag"},
    },
    {
        "id": 9, "section": 1, "kind": "write",
        "title": "Promote a Selected Club Member",
        "explanation": "Promote the selected club member to senior if their current role is member.",
        "params": [
            p("player_tag", "Player tag", default="#99JVPYY0Q", options="player_tags"),
            p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags"),
        ],
        "sql": """UPDATE Players
SET club_role = 'senior'
WHERE player_tag = :player_tag
  AND club_tag = :club_tag
  AND club_role = 'member';""",
        "watch": {"before": PLAYER_WATCH_BEFORE, "after": PLAYER_WATCH_AFTER, "key": "player_tag"},
    },
    {
        "id": 10, "section": 1, "kind": "write",
        "title": "Delete a Player",
        "explanation": "Delete the selected player (by default, the fictional recruit from statement 08). "
                       "Foreign keys block deleting a player who appears in recorded matches. "
                       "In Preview mode the recruit from 08 was rolled back, so this affects 0 rows "
                       "unless 08 was run with Commit.",
        "params": [p("player_tag", "Player tag", default="#CHECKPOINT2_DEMO")],
        "sql": """DELETE FROM Players
WHERE player_tag = :player_tag;""",
        "watch": {"before": PLAYER_WATCH_BEFORE, "after": PLAYER_WATCH_AFTER, "key": "player_tag"},
    },
    # ------------------------------------------------------------ INTERMEDIATE
    {
        "id": 11, "section": 2, "kind": "read",
        "title": "View Player Match History",
        "explanation": "Show the selected player's latest recorded matches with maps, brawlers, and results.",
        "params": [
            p("player_tag", "Player tag", default=DEFAULT_PLAYER, options="player_tags"),
            p("limit", "Show", "number", 10, min=1),
        ],
        "sql": """SELECT p.player_name, m.battle_time, m.battle_type,
       ma.map_name, b.brawler_name, mp.result
FROM MatchParticipants AS mp
JOIN Players AS p ON mp.player_tag = p.player_tag
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE p.player_tag = :player_tag
ORDER BY m.battle_time DESC, m.match_id DESC
LIMIT :limit;""",
    },
    {
        "id": 12, "section": 2, "kind": "read",
        "title": "View Highest-Trophy Owned Brawlers",
        "explanation": "Show the owned brawlers with the most trophies for the selected player.",
        "params": [
            p("player_tag", "Player tag", default=DEFAULT_PLAYER, options="player_tags"),
            p("limit", "Show", "number", 10, min=1),
        ],
        "sql": """SELECT b.brawler_name, b.archetype, pb.power_level,
       pb.trophies AS brawler_trophies, pb.current_win_streak
FROM PlayerBrawlers AS pb
JOIN Brawlers AS b ON pb.brawler_id = b.brawler_id
WHERE pb.player_tag = :player_tag
ORDER BY pb.trophies DESC, b.brawler_id
LIMIT :limit;""",
    },
    {
        "id": 13, "section": 2, "kind": "read",
        "title": "Compare Brawler Win Rates on a Map",
        "explanation": "Show win rates for brawlers with at least the minimum number of appearances on the selected map.",
        "params": [
            p("map_name", "Map", "select", "Pinhole Punt", "map_names"),
            p("min_appearances", "Min appearances", "number", 30, min=1),
            p("limit", "Show", "number", 10, min=1),
        ],
        "sql": """SELECT b.brawler_name, COUNT(*) AS appearances,
       COUNT(NULLIF(mp.result = 'victory', 0)) AS wins,
       ROUND(100.0 * COUNT(NULLIF(mp.result = 'victory', 0)) / COUNT(*), 2)
           AS win_rate_percent
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE ma.map_name = :map_name
GROUP BY b.brawler_id, b.brawler_name
HAVING COUNT(*) >= :min_appearances
ORDER BY win_rate_percent DESC, appearances DESC, b.brawler_name
LIMIT :limit;""",
    },
    {
        "id": 14, "section": 2, "kind": "read",
        "title": "Compare Club Member Match Performance",
        "explanation": "Show each member's appearances, wins, and win rate. Members without matches have a NULL rate.",
        "params": [p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags")],
        "sql": """SELECT p.player_tag, p.player_name,
       COUNT(mp.match_id) AS games_played,
       COUNT(NULLIF(mp.result = 'victory', 0)) AS wins,
       ROUND(100.0 * COUNT(NULLIF(mp.result = 'victory', 0))
             / NULLIF(COUNT(mp.match_id), 0), 2) AS win_rate_percent
FROM Players AS p
LEFT JOIN MatchParticipants AS mp ON p.player_tag = mp.player_tag
WHERE p.club_tag = :club_tag
GROUP BY p.player_tag, p.player_name
ORDER BY win_rate_percent DESC, games_played DESC, p.player_tag;""",
    },
    {
        "id": 15, "section": 2, "kind": "read",
        "title": "Find Members Below the Club Average",
        "explanation": "Identify members of the selected club with fewer trophies than that club's average.",
        "params": [p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags")],
        "sql": """SELECT player_tag, player_name, trophies, ranked_elo, club_role
FROM Players
WHERE club_tag = :club_tag
  AND trophies < (
      SELECT AVG(trophies)
      FROM Players
      WHERE club_tag = :club_tag
  )
ORDER BY trophies ASC;""",
    },
    {
        "id": 16, "section": 2, "kind": "read",
        "title": "Count Matches by Game Mode",
        "explanation": "Count recorded matches for each game mode, including modes with zero matches.",
        "params": [],
        "sql": """SELECT gm.mode_name, COUNT(m.match_id) AS match_count
FROM GameModes AS gm
LEFT JOIN Maps AS ma ON gm.mode_id = ma.mode_id
LEFT JOIN Matches AS m ON ma.map_id = m.map_id
GROUP BY gm.mode_id, gm.mode_name
ORDER BY match_count DESC, gm.mode_name;""",
    },
    {
        "id": 17, "section": 2, "kind": "read",
        "title": "Compare Owned Brawler Power by Class",
        "explanation": "Show classes whose owned-brawler records average at least the given power level.",
        "params": [p("min_power", "Min average power", "number", 7, min=1)],
        "sql": """SELECT b.archetype, COUNT(*) AS ownership_records,
       ROUND(AVG(pb.power_level), 2) AS average_power_level
FROM PlayerBrawlers AS pb
JOIN Brawlers AS b ON pb.brawler_id = b.brawler_id
WHERE b.archetype IS NOT NULL
GROUP BY b.archetype
HAVING AVG(pb.power_level) >= :min_power
ORDER BY average_power_level DESC, b.archetype;""",
    },
    {
        "id": 18, "section": 2, "kind": "read",
        "title": "Compare Club Entry Requirements",
        "explanation": "Find clubs whose trophy requirement exceeds the average requirement among clubs of the selected type.",
        "params": [p("club_type", "Compare against type", "select", "open", "club_types")],
        "sql": """SELECT club_tag, club_name, club_type, required_trophies
FROM Clubs
WHERE required_trophies > (
    SELECT AVG(required_trophies)
    FROM Clubs
    WHERE club_type = :club_type
)
ORDER BY required_trophies DESC, club_tag;""",
    },
    {
        "id": 19, "section": 2, "kind": "read",
        "title": "Count Appearances by Battle Type and Class",
        "explanation": "Count recorded participant appearances for each battle type and known brawler class.",
        "params": [p("limit", "Show", "number", 25, min=1)],
        "sql": """SELECT m.battle_type, b.archetype, COUNT(*) AS appearances
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE b.archetype IS NOT NULL
GROUP BY m.battle_type, b.archetype
ORDER BY appearances DESC, m.battle_type, b.archetype
LIMIT :limit;""",
    },
    {
        "id": 20, "section": 2, "kind": "write",
        "title": "Raise Club Entry Requirements",
        "explanation": "Add trophies to the requirement of open clubs below a threshold that have at least N recorded members.",
        "params": [
            p("increase", "Increase by", "number", 1000, min=0),
            p("below", "Requirement below", "number", 5000, min=0),
            p("min_members", "Min members", "number", 5, min=1),
        ],
        "sql": """UPDATE Clubs
SET required_trophies = required_trophies + :increase
WHERE club_type = 'open'
  AND required_trophies < :below
  AND club_tag IN (
      SELECT p.club_tag
      FROM Players AS p
      WHERE p.club_tag IS NOT NULL
      GROUP BY p.club_tag
      HAVING COUNT(*) >= :min_members
  );""",
        "watch": {
            "before": """SELECT club_tag, club_name, club_type, required_trophies
FROM Clubs
WHERE club_type = 'open'
  AND required_trophies < :below
  AND club_tag IN (
      SELECT p.club_tag FROM Players AS p WHERE p.club_tag IS NOT NULL
      GROUP BY p.club_tag HAVING COUNT(*) >= :min_members
  )
ORDER BY club_tag""",
            "after": """SELECT club_tag, club_name, club_type, required_trophies
FROM Clubs WHERE club_tag IN ({keys}) ORDER BY club_tag""",
        },
    },
    # ----------------------------------------------------------------- COMPLEX
    {
        "id": 21, "section": 3, "kind": "read",
        "title": "Find Players with a Victory Using a Class",
        "explanation": "Find players with at least one recorded victory while using a brawler of the selected class (correlated EXISTS).",
        "params": [
            p("archetype", "Class", "select", "Assassin", "archetypes"),
            p("limit", "Show", "number", 25, min=1),
        ],
        "sql": """SELECT p.player_tag, p.player_name
FROM Players AS p
WHERE EXISTS (
    SELECT 1
    FROM MatchParticipants AS mp
    JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
    WHERE mp.player_tag = p.player_tag
      AND mp.result = 'victory'
      AND b.archetype = :archetype
)
ORDER BY p.player_tag
LIMIT :limit;""",
    },
    {
        "id": 22, "section": 3, "kind": "read",
        "title": "Find Owned Brawlers Unused in Recorded Matches",
        "explanation": "Find owned brawlers with no appearance by that owner in the recorded match history (NOT EXISTS).",
        "params": [p("limit", "Show", "number", 50, min=1)],
        "sql": """SELECT pb.player_tag, b.brawler_name, pb.power_level, pb.trophies
FROM PlayerBrawlers AS pb
JOIN Brawlers AS b ON pb.brawler_id = b.brawler_id
WHERE NOT EXISTS (
    SELECT 1
    FROM MatchParticipants AS mp
    WHERE mp.player_tag = pb.player_tag
      AND mp.brawler_id = pb.brawler_id
)
ORDER BY pb.trophies DESC, pb.player_tag, b.brawler_id
LIMIT :limit;""",
    },
    {
        "id": 23, "section": 3, "kind": "read",
        "title": "Find Players with Wins on Two Maps",
        "explanation": "Find player tags with recorded victories on both the selected map and the most-played other map (INTERSECT).",
        "params": [
            p("map_name", "Map", "select", "Pinhole Punt", "map_names"),
            p("limit", "Show", "number", 25, min=1),
        ],
        # MATERIALIZED makes SQLite compute the CTE once instead of per row:
        # identical results, ~0.1 s instead of ~60 s.
        "sql": """WITH other_map AS MATERIALIZED (
    SELECT ma.map_id
    FROM Matches AS m
    JOIN Maps AS ma ON m.map_id = ma.map_id
    WHERE ma.map_name <> :map_name
    GROUP BY ma.map_id
    ORDER BY COUNT(*) DESC, ma.map_id
    LIMIT 1
)
SELECT mp.player_tag
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
WHERE mp.result = 'victory' AND ma.map_name = :map_name
INTERSECT
SELECT mp.player_tag
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN other_map AS om ON m.map_id = om.map_id
WHERE mp.result = 'victory'
ORDER BY player_tag
LIMIT :limit;""",
    },
    {
        "id": 24, "section": 3, "kind": "read",
        "title": "Find Brawlers Used in One Mode but Not Another",
        "explanation": "List brawlers with a recorded appearance in the first mode and none in the second (EXCEPT).",
        "params": [
            p("mode_a", "Used in", "select", "brawlBall", "mode_names"),
            p("mode_b", "Never used in", "select", "gemGrab", "mode_names"),
            p("limit", "Show", "number", 25, min=1),
        ],
        "sql": """WITH mode_brawlers AS (
    SELECT gm.mode_name, b.brawler_id, b.brawler_name
    FROM MatchParticipants AS mp
    JOIN Matches AS m ON mp.match_id = m.match_id
    JOIN Maps AS ma ON m.map_id = ma.map_id
    JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
    JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
)
SELECT brawler_id, brawler_name
FROM mode_brawlers
WHERE mode_name = :mode_a COLLATE NOCASE
EXCEPT
SELECT brawler_id, brawler_name
FROM mode_brawlers
WHERE mode_name = :mode_b COLLATE NOCASE
ORDER BY brawler_name, brawler_id
LIMIT :limit;""",
    },
    {
        "id": 25, "section": 3, "kind": "read",
        "title": "Shortlist Club Members for Promotion",
        "explanation": "List regular members of the selected club who meet the trophy or ranked ELO bar, and which criteria they meet (UNION + CASE).",
        "params": [
            p("club_tag", "Club tag", default=DEFAULT_CLUB, options="club_tags"),
            p("min_trophies", "Min trophies", "number", 180000, min=0),
            p("min_elo", "Min ranked ELO", "number", 6000, min=0),
            p("limit", "Show", "number", 25, min=1),
        ],
        "sql": """WITH qualifying_criteria AS (
    SELECT player_tag, 'Trophies' AS criterion
    FROM Players
    WHERE club_tag = :club_tag AND club_role = 'member'
      AND trophies >= :min_trophies

    UNION

    SELECT player_tag, 'Ranked ELO' AS criterion
    FROM Players
    WHERE club_tag = :club_tag AND club_role = 'member'
      AND ranked_elo >= :min_elo
)
SELECT p.player_tag, p.player_name, p.trophies, p.ranked_elo,
       CASE WHEN COUNT(*) = 2 THEN 'Trophies and Ranked ELO'
            ELSE MIN(qc.criterion)
       END AS criteria_met
FROM qualifying_criteria AS qc
JOIN Players AS p ON qc.player_tag = p.player_tag
GROUP BY p.player_tag, p.player_name, p.trophies, p.ranked_elo
ORDER BY p.trophies DESC, p.player_tag
LIMIT :limit;""",
    },
    {
        "id": 26, "section": 3, "kind": "read",
        "title": "Find Most-Used Brawlers by Map",
        "explanation": "Rank brawlers by participant appearances on each map and return all brawlers tied for first (DENSE_RANK).",
        "params": [],
        "sql": """WITH appearances AS (
    SELECT m.map_id, mp.brawler_id, COUNT(*) AS appearance_count
    FROM MatchParticipants AS mp
    JOIN Matches AS m ON mp.match_id = m.match_id
    GROUP BY m.map_id, mp.brawler_id
),
ranked AS (
    SELECT map_id, brawler_id, appearance_count,
           DENSE_RANK() OVER (
               PARTITION BY map_id ORDER BY appearance_count DESC
           ) AS usage_rank
    FROM appearances
)
SELECT ma.map_name, b.brawler_name, r.appearance_count
FROM ranked AS r
JOIN Maps AS ma ON r.map_id = ma.map_id
JOIN Brawlers AS b ON r.brawler_id = b.brawler_id
WHERE r.usage_rank = 1
ORDER BY ma.map_name, b.brawler_name;""",
    },
    {
        "id": 27, "section": 3, "kind": "read",
        "title": "Find Each Player's Latest Recorded Match",
        "explanation": "Return one latest match per player, using the match ID to break timestamp ties (ROW_NUMBER).",
        "params": [p("limit", "Show", "number", 25, min=1)],
        "sql": """WITH ranked_matches AS (
    SELECT mp.player_tag, mp.brawler_id, mp.result, m.battle_time,
           m.match_id, m.map_id,
           ROW_NUMBER() OVER (
               PARTITION BY mp.player_tag
               ORDER BY m.battle_time DESC, m.match_id DESC
           ) AS match_number
    FROM MatchParticipants AS mp
    JOIN Matches AS m ON mp.match_id = m.match_id
)
SELECT p.player_tag, p.player_name, rm.match_id, rm.battle_time,
       ma.map_name, b.brawler_name, rm.result
FROM ranked_matches AS rm
JOIN Players AS p ON rm.player_tag = p.player_tag
JOIN Maps AS ma ON rm.map_id = ma.map_id
JOIN Brawlers AS b ON rm.brawler_id = b.brawler_id
WHERE rm.match_number = 1
ORDER BY p.player_tag
LIMIT :limit;""",
    },
    {
        "id": 28, "section": 3, "kind": "read",
        "title": "Find Players Below Their Own Club's Trophy Average",
        "explanation": "Compare each club member's trophy total against the average for their own club (correlated subquery).",
        "params": [p("limit", "Show", "number", 25, min=1)],
        "sql": """SELECT p.player_tag, p.player_name, p.club_tag, p.trophies
FROM Players AS p
WHERE p.club_tag IS NOT NULL
  AND p.trophies < (
      SELECT AVG(peer.trophies)
      FROM Players AS peer
      WHERE peer.club_tag = p.club_tag
  )
ORDER BY p.club_tag, p.trophies, p.player_tag
LIMIT :limit;""",
    },
    {
        "id": 29, "section": 3, "kind": "read",
        "title": "Summarize Player Performance by Game Mode",
        "explanation": "Show the selected player's wins, losses, other outcomes, and win rate by game mode.",
        "params": [p("player_tag", "Player tag", default=DEFAULT_PLAYER, options="player_tags")],
        "sql": """WITH mode_stats AS (
    SELECT gm.mode_id, gm.mode_name, COUNT(*) AS matches_played,
           SUM(CASE WHEN mp.result = 'victory' THEN 1 ELSE 0 END) AS wins,
           SUM(CASE WHEN mp.result = 'defeat' THEN 1 ELSE 0 END) AS losses,
           SUM(CASE WHEN mp.result IN ('victory', 'defeat') THEN 0 ELSE 1 END)
               AS other_outcomes
    FROM MatchParticipants AS mp
    JOIN Matches AS m ON mp.match_id = m.match_id
    JOIN Maps AS ma ON m.map_id = ma.map_id
    JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
    WHERE mp.player_tag = :player_tag
    GROUP BY gm.mode_id, gm.mode_name
)
SELECT mode_name, matches_played, wins, losses, other_outcomes,
       ROUND(100.0 * wins / matches_played, 2) AS win_rate_percent
FROM mode_stats
ORDER BY matches_played DESC, mode_name, mode_id;""",
    },
    {
        "id": 30, "section": 3, "kind": "ddl",
        "title": "Create Map Brawler Performance View",
        "explanation": "Create a reusable view of participant appearances, wins, and win rates by map and brawler. "
                       "IF NOT EXISTS makes this safe to run again.",
        "params": [],
        "sql": """CREATE VIEW IF NOT EXISTS Checkpoint2_MapBrawlerPerformance AS
SELECT ma.map_id, ma.map_name, b.brawler_id, b.brawler_name,
       COUNT(*) AS appearances,
       SUM(CASE WHEN mp.result = 'victory' THEN 1 ELSE 0 END) AS wins,
       ROUND(100.0 * SUM(CASE WHEN mp.result = 'victory' THEN 1 ELSE 0 END)
             / COUNT(*), 2) AS win_rate_percent
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
GROUP BY ma.map_id, ma.map_name, b.brawler_id, b.brawler_name;""",
    },
    {
        "id": 31, "section": 3, "kind": "read",
        "title": "Preview Map Brawler Performance",
        "explanation": "Query the Checkpoint2_MapBrawlerPerformance view to show the map-brawler pairs with the most appearances.",
        "params": [p("limit", "Show", "number", 10, min=1)],
        "sql": """SELECT map_name, brawler_name, appearances, wins, win_rate_percent
FROM Checkpoint2_MapBrawlerPerformance
ORDER BY appearances DESC, map_id, brawler_id
LIMIT :limit;""",
    },
]

QUERIES_BY_ID = {q["id"]: q for q in QUERIES}


# ----------------------------------------------------------------------------
# Supplementary read-only queries used by the Dashboard / Brawlers / Maps /
# Players pages. Where a page can use one of the 31 statements above it does;
# these fill the gaps (several build on the Statement 30 view).
# ----------------------------------------------------------------------------
BRAWLER_STATS = """SELECT b.brawler_id, b.brawler_name, b.archetype,
       COALESCE(u.appearances, 0) AS appearances,
       COALESCE(u.wins, 0) AS wins,
       u.win_rate_percent,
       COALESCE(o.owners, 0) AS owners,
       o.average_power_level
FROM Brawlers AS b
LEFT JOIN (
    SELECT brawler_id, SUM(appearances) AS appearances, SUM(wins) AS wins,
           ROUND(100.0 * SUM(wins) / SUM(appearances), 2) AS win_rate_percent
    FROM Checkpoint2_MapBrawlerPerformance
    GROUP BY brawler_id
) AS u ON u.brawler_id = b.brawler_id
LEFT JOIN (
    SELECT brawler_id, COUNT(*) AS owners, ROUND(AVG(power_level), 2) AS average_power_level
    FROM PlayerBrawlers
    GROUP BY brawler_id
) AS o ON o.brawler_id = b.brawler_id"""

EXPLORE = {
    "overview": {
        "params": [],
        "sql": """SELECT (SELECT COUNT(*) FROM Players) AS players,
       (SELECT COUNT(*) FROM Clubs) AS clubs,
       (SELECT COUNT(*) FROM Brawlers) AS brawlers,
       (SELECT COUNT(*) FROM Maps) AS maps,
       (SELECT COUNT(*) FROM Matches) AS matches,
       (SELECT COUNT(*) FROM MatchParticipants) AS appearances,
       (SELECT COUNT(DISTINCT player_tag) FROM MatchParticipants) AS players_with_matches,
       (SELECT ROUND(AVG(duration), 0) FROM Matches) AS average_duration_seconds,
       (SELECT MIN(battle_time) FROM Matches) AS first_battle,
       (SELECT MAX(battle_time) FROM Matches) AS last_battle;""",
    },
    "battle_types": {
        "params": [],
        "sql": """SELECT battle_type, COUNT(*) AS matches
FROM Matches
GROUP BY battle_type
ORDER BY matches DESC;""",
    },
    "class_usage": {
        "params": [],
        "sql": """SELECT b.archetype, COUNT(*) AS appearances,
       ROUND(100.0 * SUM(mp.result = 'victory') / COUNT(*), 2) AS win_rate_percent
FROM MatchParticipants AS mp
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE b.archetype IS NOT NULL
GROUP BY b.archetype
ORDER BY appearances DESC;""",
    },
    "top_brawlers": {
        "params": [p("limit", "Show", "number", 10, min=1)],
        "sql": BRAWLER_STATS + """
WHERE u.appearances IS NOT NULL
ORDER BY appearances DESC, b.brawler_id
LIMIT :limit;""",
    },
    "top_players": {
        "params": [p("limit", "Show", "number", 10, min=1)],
        "sql": """SELECT p.player_tag, p.player_name, p.trophies, p.ranked_elo,
       p.club_tag, c.club_name
FROM Players AS p
LEFT JOIN Clubs AS c ON p.club_tag = c.club_tag
ORDER BY p.trophies DESC, p.player_tag
LIMIT :limit;""",
    },
    "top_clubs": {
        "params": [p("limit", "Show", "number", 10, min=1)],
        "sql": """SELECT c.club_tag, c.club_name, c.club_type, c.required_trophies,
       COUNT(p.player_tag) AS recorded_members,
       ROUND(AVG(p.trophies), 0) AS average_trophies
FROM Clubs AS c
JOIN Players AS p ON p.club_tag = c.club_tag
GROUP BY c.club_tag, c.club_name, c.club_type, c.required_trophies
ORDER BY recorded_members DESC, average_trophies DESC
LIMIT :limit;""",
    },
    "brawler_list": {
        "params": [],
        "sql": BRAWLER_STATS + "\nORDER BY b.brawler_name;",
    },
    "brawler_detail": {
        "params": [p("brawler_id", "Brawler", "number", 16000000)],
        "sql": BRAWLER_STATS + "\nWHERE b.brawler_id = :brawler_id;",
    },
    "brawler_maps": {
        "params": [p("brawler_id", "Brawler", "number", 16000000),
                   p("min_appearances", "Min appearances", "number", 10, min=1)],
        "sql": """SELECT map_id, map_name, appearances, wins, win_rate_percent
FROM Checkpoint2_MapBrawlerPerformance
WHERE brawler_id = :brawler_id AND appearances >= :min_appearances
ORDER BY win_rate_percent DESC, appearances DESC
LIMIT 8;""",
    },
    "brawler_modes": {
        "params": [p("brawler_id", "Brawler", "number", 16000000)],
        "sql": """SELECT gm.mode_name, COUNT(*) AS appearances,
       ROUND(100.0 * SUM(mp.result = 'victory') / COUNT(*), 2) AS win_rate_percent
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
WHERE mp.brawler_id = :brawler_id
GROUP BY gm.mode_id, gm.mode_name
ORDER BY appearances DESC;""",
    },
    "brawler_owners": {
        "params": [p("brawler_id", "Brawler", "number", 16000000)],
        "sql": """SELECT p.player_tag, p.player_name, pb.power_level,
       pb.trophies AS brawler_trophies, pb.current_win_streak
FROM PlayerBrawlers AS pb
JOIN Players AS p ON pb.player_tag = p.player_tag
WHERE pb.brawler_id = :brawler_id
ORDER BY pb.trophies DESC, p.player_tag
LIMIT 10;""",
    },
    "map_list": {
        "params": [],
        "sql": """SELECT ma.map_id, ma.map_name, gm.mode_name, COUNT(m.match_id) AS matches
FROM Maps AS ma
JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
LEFT JOIN Matches AS m ON m.map_id = ma.map_id
GROUP BY ma.map_id, ma.map_name, gm.mode_name
ORDER BY matches DESC, ma.map_name;""",
    },
    "map_detail": {
        "params": [p("map_id", "Map", "number", 10)],
        "sql": """SELECT ma.map_id, ma.map_name, gm.mode_name,
       COUNT(m.match_id) AS matches,
       ROUND(AVG(m.duration), 0) AS average_duration_seconds,
       MIN(m.battle_time) AS first_battle, MAX(m.battle_time) AS last_battle
FROM Maps AS ma
JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
LEFT JOIN Matches AS m ON m.map_id = ma.map_id
WHERE ma.map_id = :map_id
GROUP BY ma.map_id, ma.map_name, gm.mode_name;""",
    },
    "map_most_used": {
        "params": [p("map_id", "Map", "number", 10)],
        "sql": """SELECT brawler_id, brawler_name, appearances, wins, win_rate_percent
FROM Checkpoint2_MapBrawlerPerformance
WHERE map_id = :map_id
ORDER BY appearances DESC, brawler_id
LIMIT 10;""",
    },
    "map_battle_types": {
        "params": [p("map_id", "Map", "number", 10)],
        "sql": """SELECT battle_type, COUNT(*) AS matches
FROM Matches
WHERE map_id = :map_id
GROUP BY battle_type
ORDER BY matches DESC;""",
    },
    "player_search": {
        "params": [p("q", "Search", default="")],
        "sql": """SELECT p.player_tag, p.player_name, p.trophies, p.ranked_elo, p.club_tag, c.club_name
FROM Players AS p
LEFT JOIN Clubs AS c ON p.club_tag = c.club_tag
WHERE p.player_tag = UPPER(:q) OR p.player_tag = '#' || UPPER(:q)
   OR p.player_name LIKE '%' || :q || '%'
ORDER BY (p.player_tag = UPPER(:q) OR p.player_tag = '#' || UPPER(:q)) DESC, p.trophies DESC
LIMIT 25;""",
    },
    "club_search": {
        "params": [p("q", "Search", default="")],
        "sql": """SELECT c.club_tag, c.club_name, c.club_type, c.required_trophies,
       COUNT(p.player_tag) AS recorded_members
FROM Clubs AS c
LEFT JOIN Players AS p ON p.club_tag = c.club_tag
WHERE c.club_tag = UPPER(:q) OR c.club_tag = '#' || UPPER(:q)
   OR c.club_name LIKE '%' || :q || '%'
GROUP BY c.club_tag, c.club_name, c.club_type, c.required_trophies
ORDER BY recorded_members DESC, c.club_tag
LIMIT 25;""",
    },
    "player_club": {
        "params": [p("player_tag", "Player tag", default=DEFAULT_PLAYER)],
        "sql": """SELECT c.club_tag, c.club_name, c.club_type, p.club_role,
       (SELECT COUNT(*) FROM MatchParticipants WHERE player_tag = p.player_tag) AS recorded_matches,
       (SELECT COUNT(*) FROM PlayerBrawlers WHERE player_tag = p.player_tag) AS brawlers_owned
FROM Players AS p
LEFT JOIN Clubs AS c ON p.club_tag = c.club_tag
WHERE p.player_tag = :player_tag;""",
    },
    "club_detail": {
        "params": [p("club_tag", "Club tag", default=DEFAULT_CLUB)],
        "sql": """SELECT club_tag, club_name, club_type, required_trophies, total_trophies
FROM Clubs
WHERE club_tag = :club_tag;""",
    },
}
