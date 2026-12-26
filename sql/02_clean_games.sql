-- One row per usable game.
-- Dropped: wrong number of players/teams/winners, impossible lengths (over
-- 90 minutes), and games with events before 0:00.

DROP TABLE IF EXISTS clean_games;

CREATE TABLE clean_games AS
WITH game_check AS (
    SELECT game_id,
           MAX(game_length) AS game_length
    FROM game_players_stats
    GROUP BY game_id
    HAVING COUNT(*) = 10
       AND COUNT(DISTINCT team_id) = 2
       AND SUM(win) = 5
       AND MAX(game_length) <= 90 * 60
)
SELECT m.game_id,
       m.match_id,
       m.date,
       CAST(strftime('%Y', m.date) AS INTEGER) AS year,
       m.league_name,
       g.game_length
FROM game_metadata m
JOIN game_check g ON g.game_id = m.game_id
WHERE m.game_id NOT IN (SELECT game_id FROM game_events WHERE timestamp < 0);

CREATE UNIQUE INDEX idx_clean ON clean_games (game_id);
