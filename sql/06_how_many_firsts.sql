-- Of the first kill, first tower and first dragon, how many did a team get,
-- and how often did it win? Only games where all three are known.
WITH known AS (
    SELECT game_id
    FROM first_objectives
    WHERE objective IN ('First kill', 'First tower', 'First dragon')
    GROUP BY game_id
    HAVING COUNT(*) = 3
),
teams AS (
    SELECT DISTINCT p.game_id, p.team_id, p.win
    FROM game_players_stats p
    JOIN known k ON k.game_id = p.game_id
),
counted AS (
    SELECT t.game_id, t.team_id, t.win,
           COUNT(f.objective) AS firsts
    FROM teams t
    LEFT JOIN first_objectives f
           ON f.game_id = t.game_id
          AND f.team_id = t.team_id
          AND f.objective IN ('First kill', 'First tower', 'First dragon')
    GROUP BY t.game_id, t.team_id, t.win
)
SELECT firsts,
       COUNT(*) AS team_games,
       SUM(win) AS wins,
       ROUND(100.0 * AVG(win), 1) AS win_pct
FROM counted
GROUP BY firsts
ORDER BY firsts;
