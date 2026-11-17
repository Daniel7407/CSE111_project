-- ============================================================================
-- CSE 111 Fall 2026: Project Checkpoint 2 Script
-- Project Title: Brawl Stars Analytics
-- Team Members: Daniel Pulido-Alaniz, Rafael Lastre
-- File: Checkpoint2-script.sql
-- ============================================================================
-- ============================================================================
-- SCHEMA MODIFICATIONS SINCE CHECKPOINT 1
-- ============================================================================
-- Modifications:
-- 1. Added an index on MatchParticipants(player_tag, brawler_id) for match history lookups.
-- 2. Added an index on Players(club_tag) for roster and club-average lookups.
-- Statement 30 defines a reporting view.
-- ============================================================================
-- ============================================================================
-- MEMBER CONTRIBUTIONS SUMMARY (GROUPED AT THE TOP)
-- ============================================================================
-- Each statement has a total contribution of 100%.
--
-- SECTION 1: SIMPLE STATEMENTS
-- Statement 01: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 02: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 03: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 04: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 05: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 06: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 07: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 08: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 09: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 10: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
--
-- SECTION 2: INTERMEDIATE STATEMENTS
-- Statement 11: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 12: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 13: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 14: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 15: Daniel Pulido-Alaniz: 0%, Rafael Lastre: 100%
-- Statement 16: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 17: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 18: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 19: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 20: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
--
-- SECTION 3: COMPLEX STATEMENTS
-- Statement 21: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 22: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 23: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 24: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 25: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 26: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 27: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 28: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 29: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 30: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- Statement 31: Daniel Pulido-Alaniz: 100%, Rafael Lastre: 0%
-- ============================================================================
-- Savepoints roll back the demonstration data changes.
-- The two setup indexes and the reporting view are saved in the database.
.bail on
-- Ensure SQLite foreign key constraints are enforced
PRAGMA foreign_keys = ON;
-- Set output format for readability during evaluation
.headers on
.mode column
.nullvalue NULL
.changes on

-- Create the lookup indexes before running the numbered statements.
CREATE INDEX IF NOT EXISTS idx_mp_player_brawler
ON MatchParticipants(player_tag, brawler_id);

CREATE INDEX IF NOT EXISTS idx_players_club
ON Players(club_tag);
-- ============================================================================
-- SECTION 1: SIMPLE STATEMENTS (10 Statements)
-- Focus: Single-table lookups, filtering, sorting, aggregation, and single-row DML.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Statement 01: Search Player Profile
-- Explanation: Look up the selected player's trophies, victories, ranked ELO, and club role.
-- ----------------------------------------------------------------------------
.print "=== Statement 01: Search Player Profile ==="
SELECT player_tag, player_name, trophies,
       three_vs_three_victories, ranked_elo, club_role
FROM Players
WHERE player_tag = '#Q2JU8GRVJ';

-- ----------------------------------------------------------------------------
-- Statement 02: Find Brawlers by Class
-- Explanation: List Assassin brawlers in alphabetical order.
-- ----------------------------------------------------------------------------
.print "=== Statement 02: Find Brawlers by Class ==="
SELECT brawler_id, brawler_name, archetype
FROM Brawlers
WHERE archetype = 'Assassin'
ORDER BY brawler_name;

-- ----------------------------------------------------------------------------
-- Statement 03: Find Maps for Brawl Ball
-- Explanation: List the maps assigned to game mode 4 (Brawl Ball).
-- ----------------------------------------------------------------------------
.print "=== Statement 03: Find Maps for Brawl Ball ==="
SELECT map_id, map_name, mode_id
FROM Maps
WHERE mode_id = 4
ORDER BY map_name;

-- ----------------------------------------------------------------------------
-- Statement 04: Review Club Roster
-- Explanation: List members of the selected club, starting with the highest trophy totals.
-- ----------------------------------------------------------------------------
.print "=== Statement 04: Review Club Roster ==="
SELECT player_tag, player_name, club_role, trophies, ranked_elo
FROM Players
WHERE club_tag = '#82JL08JUP'
ORDER BY trophies DESC;

-- ----------------------------------------------------------------------------
-- Statement 05: Search Brawlers by Partial Name
-- Explanation: Find brawlers whose names contain the text 'col'.
-- ----------------------------------------------------------------------------
.print "=== Statement 05: Search Brawlers by Partial Name ==="
SELECT brawler_id, brawler_name, archetype
FROM Brawlers
WHERE brawler_name LIKE '%col%'
ORDER BY brawler_name;

-- ----------------------------------------------------------------------------
-- Statement 06: Summarize Club Member Statistics
-- Explanation: Count the selected club's members and calculate average trophies and ranked ELO.
-- ----------------------------------------------------------------------------
.print "=== Statement 06: Summarize Club Member Statistics ==="
SELECT COUNT(*) AS total_members,
       ROUND(AVG(trophies), 0) AS average_trophies,
       ROUND(AVG(ranked_elo), 0) AS average_ranked_elo
FROM Players
WHERE club_tag = '#82JL08JUP';

SAVEPOINT roster_demo;

-- ----------------------------------------------------------------------------
-- Statement 07: Remove a Member from the Club
-- Explanation: Clear the selected player's club affiliation and role while retaining their profile.
-- ----------------------------------------------------------------------------
.print "=== Statement 07: Remove a Member from the Club ==="
UPDATE Players
SET club_tag = NULL, club_role = NULL
WHERE player_tag = '#88Q0CPQC'
  AND club_tag = '#82JL08JUP';

-- ----------------------------------------------------------------------------
-- Statement 08: Add a New Club Member
-- Explanation: Insert a fictional recruit and assign them to the selected club.
-- ----------------------------------------------------------------------------
.print "=== Statement 08: Add a New Club Member ==="
INSERT INTO Players (
    player_tag, player_name, trophies, three_vs_three_victories,
    ranked_elo, club_tag, club_role
)
VALUES ('#CHECKPOINT2_DEMO', 'Checkpoint 2 Demo Recruit',
        170000, 15000, 5000, '#82JL08JUP', 'member');

-- ----------------------------------------------------------------------------
-- Statement 09: Promote a Selected Club Member
-- Explanation: Promote the selected club member to senior if their current role is member.
-- ----------------------------------------------------------------------------
.print "=== Statement 09: Promote a Selected Club Member ==="
UPDATE Players
SET club_role = 'senior'
WHERE player_tag = '#99JVPYY0Q'
  AND club_tag = '#82JL08JUP'
  AND club_role = 'member';

-- ----------------------------------------------------------------------------
-- Statement 10: Delete the Fictional Recruit
-- Explanation: Delete the fictional recruit created in statement 08.
-- ----------------------------------------------------------------------------
.print "=== Statement 10: Delete the Fictional Recruit ==="
DELETE FROM Players
WHERE player_tag = '#CHECKPOINT2_DEMO';

ROLLBACK TO roster_demo;
RELEASE roster_demo;

-- ============================================================================
-- SECTION 2: INTERMEDIATE STATEMENTS (10 Statements)
-- Focus: Joins, grouped aggregates, scalar subqueries, and conditional updates.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Statement 11: View Player Match History
-- Explanation: Show the selected player's ten latest recorded matches with maps, brawlers, and results.
-- ----------------------------------------------------------------------------
.print "=== Statement 11: View Player Match History ==="
SELECT p.player_name, m.battle_time, m.battle_type,
       ma.map_name, b.brawler_name, mp.result
FROM MatchParticipants AS mp
JOIN Players AS p ON mp.player_tag = p.player_tag
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE p.player_tag = '#Q2JU8GRVJ'
ORDER BY m.battle_time DESC, m.match_id DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Statement 12: View Highest-Trophy Owned Brawlers
-- Explanation: Show the ten owned brawlers with the most trophies for the selected player.
-- ----------------------------------------------------------------------------
.print "=== Statement 12: View Highest-Trophy Owned Brawlers ==="
SELECT b.brawler_name, b.archetype, pb.power_level,
       pb.trophies AS brawler_trophies, pb.current_win_streak
FROM PlayerBrawlers AS pb
JOIN Brawlers AS b ON pb.brawler_id = b.brawler_id
WHERE pb.player_tag = '#Q2JU8GRVJ'
ORDER BY pb.trophies DESC, b.brawler_id
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Statement 13: Compare Brawler Win Rates on Pinhole Punt
-- Explanation: Show win rates for brawlers with at least 30 participant appearances on Pinhole Punt.
-- ----------------------------------------------------------------------------
.print "=== Statement 13: Compare Brawler Win Rates on Pinhole Punt ==="
SELECT b.brawler_name, COUNT(*) AS appearances,
       COUNT(NULLIF(mp.result = 'victory', 0)) AS wins,
       ROUND(100.0 * COUNT(NULLIF(mp.result = 'victory', 0)) / COUNT(*), 2)
           AS win_rate_percent
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE ma.map_name = 'Pinhole Punt'
GROUP BY b.brawler_id, b.brawler_name
HAVING COUNT(*) >= 30
ORDER BY win_rate_percent DESC, appearances DESC, b.brawler_name
LIMIT 10;

-- ----------------------------------------------------------------------------
-- Statement 14: Compare Club Member Match Performance
-- Explanation: Show each member's appearances, wins, and win rate. Members without matches have a NULL rate.
-- ----------------------------------------------------------------------------
.print "=== Statement 14: Compare Club Member Match Performance ==="
SELECT p.player_tag, p.player_name,
       COUNT(mp.match_id) AS games_played,
       COUNT(NULLIF(mp.result = 'victory', 0)) AS wins,
       ROUND(100.0 * COUNT(NULLIF(mp.result = 'victory', 0))
             / NULLIF(COUNT(mp.match_id), 0), 2) AS win_rate_percent
FROM Players AS p
LEFT JOIN MatchParticipants AS mp ON p.player_tag = mp.player_tag
WHERE p.club_tag = '#82JL08JUP'
GROUP BY p.player_tag, p.player_name
ORDER BY win_rate_percent DESC, games_played DESC, p.player_tag;

-- ----------------------------------------------------------------------------
-- Statement 15: Find Members Below the Selected Club Average
-- Explanation: Identify members of the selected club with fewer trophies than that club's average.
-- ----------------------------------------------------------------------------
.print "=== Statement 15: Find Members Below the Selected Club Average ==="
SELECT player_tag, player_name, trophies, ranked_elo, club_role
FROM Players
WHERE club_tag = '#82JL08JUP'
  AND trophies < (
      SELECT AVG(trophies)
      FROM Players
      WHERE club_tag = '#82JL08JUP'
  )
ORDER BY trophies ASC;

-- ----------------------------------------------------------------------------
-- Statement 16: Count Matches by Game Mode
-- Explanation: Count recorded matches for each game mode, including modes with zero matches.
-- ----------------------------------------------------------------------------
.print "=== Statement 16: Count Matches by Game Mode ==="
SELECT gm.mode_name, COUNT(m.match_id) AS match_count
FROM GameModes AS gm
LEFT JOIN Maps AS ma ON gm.mode_id = ma.mode_id
LEFT JOIN Matches AS m ON ma.map_id = m.map_id
GROUP BY gm.mode_id, gm.mode_name
ORDER BY match_count DESC, gm.mode_name;

-- ----------------------------------------------------------------------------
-- Statement 17: Compare Owned Brawler Power by Class
-- Explanation: Show classes whose owned-brawler records average at least power level 7.
-- ----------------------------------------------------------------------------
.print "=== Statement 17: Compare Owned Brawler Power by Class ==="
SELECT b.archetype, COUNT(*) AS ownership_records,
       ROUND(AVG(pb.power_level), 2) AS average_power_level
FROM PlayerBrawlers AS pb
JOIN Brawlers AS b ON pb.brawler_id = b.brawler_id
WHERE b.archetype IS NOT NULL
GROUP BY b.archetype
HAVING AVG(pb.power_level) >= 7
ORDER BY average_power_level DESC, b.archetype;

-- ----------------------------------------------------------------------------
-- Statement 18: Compare Club Entry Requirements
-- Explanation: Find clubs whose trophy requirement exceeds the average requirement among open clubs.
-- ----------------------------------------------------------------------------
.print "=== Statement 18: Compare Club Entry Requirements ==="
SELECT club_tag, club_name, club_type, required_trophies
FROM Clubs
WHERE required_trophies > (
    SELECT AVG(required_trophies)
    FROM Clubs
    WHERE club_type = 'open'
)
ORDER BY required_trophies DESC, club_tag;

-- ----------------------------------------------------------------------------
-- Statement 19: Count Appearances by Battle Type and Class
-- Explanation: Count recorded participant appearances for each battle type and known brawler class.
-- Shows the 25 busiest combinations.
-- ----------------------------------------------------------------------------
.print "=== Statement 19: Count Appearances by Battle Type and Class ==="
SELECT m.battle_type, b.archetype, COUNT(*) AS appearances
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
WHERE b.archetype IS NOT NULL
GROUP BY m.battle_type, b.archetype
ORDER BY appearances DESC, m.battle_type, b.archetype
LIMIT 25;

SAVEPOINT club_requirement_demo;

-- ----------------------------------------------------------------------------
-- Statement 20: Raise Club Entry Requirements
-- Explanation: Add 1,000 required trophies to open clubs below 5,000 with at least five recorded members.
-- ----------------------------------------------------------------------------
.print "=== Statement 20: Raise Club Entry Requirements ==="
UPDATE Clubs
SET required_trophies = required_trophies + 1000
WHERE club_type = 'open'
  AND required_trophies < 5000
  AND club_tag IN (
      SELECT p.club_tag
      FROM Players AS p
      WHERE p.club_tag IS NOT NULL
      GROUP BY p.club_tag
      HAVING COUNT(*) >= 5
  );

ROLLBACK TO club_requirement_demo;
RELEASE club_requirement_demo;

-- ============================================================================
-- SECTION 3: COMPLEX STATEMENTS (11 Statements)
-- Focus: Correlated subqueries, set operations, CTEs, window functions, CASE, and views.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Statement 21: Find Players with an Assassin Victory
-- Explanation: Find players with at least one recorded victory while using an Assassin brawler.
-- Shows up to 25 players in tag order.
-- ----------------------------------------------------------------------------
.print "=== Statement 21: Find Players with an Assassin Victory ==="
SELECT p.player_tag, p.player_name
FROM Players AS p
WHERE EXISTS (
    SELECT 1
    FROM MatchParticipants AS mp
    JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
    WHERE mp.player_tag = p.player_tag
      AND mp.result = 'victory'
      AND b.archetype = 'Assassin'
)
ORDER BY p.player_tag
LIMIT 25;

-- ----------------------------------------------------------------------------
-- Statement 22: Find Owned Brawlers Unused in Recorded Matches
-- Explanation: Find owned brawlers with no appearance by that owner in the recorded match history.
-- ----------------------------------------------------------------------------
.print "=== Statement 22: Find Owned Brawlers Unused in Recorded Matches ==="
SELECT pb.player_tag, b.brawler_name, pb.power_level, pb.trophies
FROM PlayerBrawlers AS pb
JOIN Brawlers AS b ON pb.brawler_id = b.brawler_id
WHERE NOT EXISTS (
    SELECT 1
    FROM MatchParticipants AS mp
    WHERE mp.player_tag = pb.player_tag
      AND mp.brawler_id = pb.brawler_id
)
ORDER BY pb.trophies DESC, pb.player_tag, b.brawler_id
LIMIT 50;

-- ----------------------------------------------------------------------------
-- Statement 23: Find Players with Wins on Two Maps
-- Explanation: Find player tags with recorded victories on both Pinhole Punt and the most-played other map.
-- Shows up to 25 players in tag order.
-- ----------------------------------------------------------------------------
.print "=== Statement 23: Find Players with Wins on Two Maps ==="
WITH other_map AS (
    SELECT ma.map_id
    FROM Matches AS m
    JOIN Maps AS ma ON m.map_id = ma.map_id
    WHERE ma.map_name <> 'Pinhole Punt'
    GROUP BY ma.map_id
    ORDER BY COUNT(*) DESC, ma.map_id
    LIMIT 1
)
SELECT mp.player_tag
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
WHERE mp.result = 'victory' AND ma.map_name = 'Pinhole Punt'
INTERSECT
SELECT mp.player_tag
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN other_map AS om ON m.map_id = om.map_id
WHERE mp.result = 'victory'
ORDER BY player_tag
LIMIT 25;

-- ----------------------------------------------------------------------------
-- Statement 24: Find Brawl Ball Brawlers Absent from Gem Grab
-- Explanation: List brawlers with a recorded Brawl Ball appearance and no recorded Gem Grab appearance.
-- Shows up to 25 brawlers in name order.
-- ----------------------------------------------------------------------------
.print "=== Statement 24: Find Brawl Ball Brawlers Absent from Gem Grab ==="
WITH mode_brawlers AS (
    SELECT gm.mode_name, b.brawler_id, b.brawler_name
    FROM MatchParticipants AS mp
    JOIN Matches AS m ON mp.match_id = m.match_id
    JOIN Maps AS ma ON m.map_id = ma.map_id
    JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
    JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
)
SELECT brawler_id, brawler_name
FROM mode_brawlers
WHERE mode_name = 'brawlBall' COLLATE NOCASE
EXCEPT
SELECT brawler_id, brawler_name
FROM mode_brawlers
WHERE mode_name = 'gemGrab' COLLATE NOCASE
ORDER BY brawler_name, brawler_id
LIMIT 25;

-- ----------------------------------------------------------------------------
-- Statement 25: Shortlist Club Members for Promotion
-- Explanation: List regular members of the selected club with at least 180,000 trophies
-- or 6,000 ranked ELO. Show which criteria each candidate meets.
-- Shows up to 25 candidates with the most trophies.
-- ----------------------------------------------------------------------------
.print "=== Statement 25: Shortlist Club Members for Promotion ==="
WITH qualifying_criteria AS (
    SELECT player_tag, 'Trophies' AS criterion
    FROM Players
    WHERE club_tag = '#82JL08JUP' AND club_role = 'member'
      AND trophies >= 180000

    UNION

    SELECT player_tag, 'Ranked ELO' AS criterion
    FROM Players
    WHERE club_tag = '#82JL08JUP' AND club_role = 'member'
      AND ranked_elo >= 6000
)
SELECT p.player_tag, p.player_name, p.trophies, p.ranked_elo,
       CASE WHEN COUNT(*) = 2 THEN 'Trophies and Ranked ELO'
            ELSE MIN(qc.criterion)
       END AS criteria_met
FROM qualifying_criteria AS qc
JOIN Players AS p ON qc.player_tag = p.player_tag
GROUP BY p.player_tag, p.player_name, p.trophies, p.ranked_elo
ORDER BY p.trophies DESC, p.player_tag
LIMIT 25;

-- ----------------------------------------------------------------------------
-- Statement 26: Find Most-Used Brawlers by Map
-- Explanation: Rank brawlers by participant appearances on each map and return all brawlers tied for first.
-- ----------------------------------------------------------------------------
.print "=== Statement 26: Find Most-Used Brawlers by Map ==="
WITH appearances AS (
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
ORDER BY ma.map_name, b.brawler_name;

-- ----------------------------------------------------------------------------
-- Statement 27: Find Each Player's Latest Recorded Match
-- Explanation: Return one latest match per player, using the match ID to break timestamp ties.
-- Shows up to 25 players in tag order.
-- ----------------------------------------------------------------------------
.print "=== Statement 27: Find Each Player's Latest Recorded Match ==="
WITH ranked_matches AS (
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
LIMIT 25;

-- ----------------------------------------------------------------------------
-- Statement 28: Find Players Below Their Own Club's Trophy Average
-- Explanation: Compare each club member's trophy total against the average for their own club.
-- Shows up to 25 members in club and trophy order.
-- ----------------------------------------------------------------------------
.print "=== Statement 28: Find Players Below Their Own Club's Trophy Average ==="
SELECT p.player_tag, p.player_name, p.club_tag, p.trophies
FROM Players AS p
WHERE p.club_tag IS NOT NULL
  AND p.trophies < (
      SELECT AVG(peer.trophies)
      FROM Players AS peer
      WHERE peer.club_tag = p.club_tag
  )
ORDER BY p.club_tag, p.trophies, p.player_tag
LIMIT 25;

-- ----------------------------------------------------------------------------
-- Statement 29: Summarize Player Performance by Game Mode
-- Explanation: Show the selected player’s recorded wins, losses, other outcomes, and win
-- rate by game mode. The rate uses all recorded matches in that mode.
-- ----------------------------------------------------------------------------
.print "=== Statement 29: Summarize Player Performance by Game Mode ==="
WITH mode_stats AS (
    SELECT gm.mode_id, gm.mode_name, COUNT(*) AS matches_played,
           SUM(CASE WHEN mp.result = 'victory' THEN 1 ELSE 0 END) AS wins,
           SUM(CASE WHEN mp.result = 'defeat' THEN 1 ELSE 0 END) AS losses,
           SUM(CASE WHEN mp.result IN ('victory', 'defeat') THEN 0 ELSE 1 END)
               AS other_outcomes
    FROM MatchParticipants AS mp
    JOIN Matches AS m ON mp.match_id = m.match_id
    JOIN Maps AS ma ON m.map_id = ma.map_id
    JOIN GameModes AS gm ON ma.mode_id = gm.mode_id
    WHERE mp.player_tag = '#Q2JU8GRVJ'
    GROUP BY gm.mode_id, gm.mode_name
)
SELECT mode_name, matches_played, wins, losses, other_outcomes,
       ROUND(100.0 * wins / matches_played, 2) AS win_rate_percent
FROM mode_stats
ORDER BY matches_played DESC, mode_name, mode_id;

-- ----------------------------------------------------------------------------
-- Statement 30: Create Map Brawler Performance View
-- Explanation: Create a reusable view of participant appearances, wins, and win rates by map and brawler.
-- ----------------------------------------------------------------------------
.print "=== Statement 30: Create Map Brawler Performance View ==="
CREATE VIEW IF NOT EXISTS Checkpoint2_MapBrawlerPerformance AS
SELECT ma.map_id, ma.map_name, b.brawler_id, b.brawler_name,
       COUNT(*) AS appearances,
       SUM(CASE WHEN mp.result = 'victory' THEN 1 ELSE 0 END) AS wins,
       ROUND(100.0 * SUM(CASE WHEN mp.result = 'victory' THEN 1 ELSE 0 END)
             / COUNT(*), 2) AS win_rate_percent
FROM MatchParticipants AS mp
JOIN Matches AS m ON mp.match_id = m.match_id
JOIN Maps AS ma ON m.map_id = ma.map_id
JOIN Brawlers AS b ON mp.brawler_id = b.brawler_id
GROUP BY ma.map_id, ma.map_name, b.brawler_id, b.brawler_name;

-- ----------------------------------------------------------------------------
-- Statement 31: Preview Map Brawler Performance
-- Explanation: Query the Checkpoint2_MapBrawlerPerformance view created in
-- statement 30 to show the 10 map–brawler pairs with the most recorded
-- appearances, along with their wins and win rates.
-- ----------------------------------------------------------------------------
.print "=== Statement 31: Preview Map Brawler Performance ==="
SELECT map_name, brawler_name, appearances, wins, win_rate_percent
FROM Checkpoint2_MapBrawlerPerformance
ORDER BY appearances DESC, map_id, brawler_id
LIMIT 10;
