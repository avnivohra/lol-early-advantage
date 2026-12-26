-- For each game, which team got the first kill, tower, dragon, herald and
-- baron, and did that team win?

DROP TABLE IF EXISTS first_objectives;

CREATE TABLE first_objectives AS
WITH events AS (
    SELECT e.game_id,
           e.timestamp,
           e.killer_id,
           CASE e.event_type
               WHEN 'player_kill'       THEN 'First kill'
               WHEN 'tower_kill'        THEN 'First tower'
               WHEN 'drake_kill'        THEN 'First dragon'
               WHEN 'dragon_kill'       THEN 'First dragon'
               WHEN 'rift_herald_kill'  THEN 'First herald'
               WHEN 'baron_nashor_kill' THEN 'First baron'
           END AS objective
    FROM game_events e
    JOIN clean_games c ON c.game_id = e.game_id
    WHERE e.event_type IN ('player_kill', 'tower_kill', 'drake_kill',
                           'dragon_kill', 'rift_herald_kill',
                           'baron_nashor_kill')
),
ranked AS (
    -- RANK keeps ties, so two events in the same second both get 1
    SELECT *,
           RANK() OVER (PARTITION BY game_id, objective
                        ORDER BY timestamp) AS event_rank
    FROM events
)
SELECT r.game_id,
       r.objective,
       MIN(r.timestamp) AS seconds,
       MIN(p.team_id)   AS team_id,
       MAX(p.win)       AS won
FROM ranked r
LEFT JOIN game_players_stats p
       ON p.game_id = r.game_id AND p.player_id = r.killer_id
WHERE r.event_rank = 1
GROUP BY r.game_id, r.objective
-- skip it if we can't tell which team was first: no killer recorded, or both
-- teams did it in the same second
HAVING COUNT(DISTINCT p.team_id) = 1
   AND COUNT(p.team_id) = COUNT(*);
