-- Better teams get more firsts AND win more, so the raw win rates mix the two.
-- This compares only games where both teams had a similar record coming in:
-- win rate over their previous 20 games within 10 points of each other.

DROP TABLE IF EXISTS team_form;

CREATE TABLE team_form AS
WITH team_games AS (
    SELECT DISTINCT c.game_id, c.date, p.team_id, p.win
    FROM clean_games c
    JOIN game_players_stats p ON p.game_id = c.game_id
)
SELECT game_id,
       team_id,
       AVG(win) OVER last_20 AS recent_win_rate,
       COUNT(*) OVER last_20 AS recent_games
FROM team_games
WINDOW last_20 AS (PARTITION BY team_id
                   ORDER BY date, game_id
                   ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING);

DROP TABLE IF EXISTS matchups;

CREATE TABLE matchups AS
SELECT game_id,
       MAX(recent_win_rate) - MIN(recent_win_rate) AS form_gap
FROM team_form
GROUP BY game_id
HAVING MIN(recent_games) = 20;

SELECT f.objective,
       CASE WHEN m.form_gap <= 0.1000001 THEN 'even' ELSE 'uneven' END AS matchup,
       COUNT(*)   AS games,
       SUM(f.won) AS wins,
       ROUND(100.0 * AVG(f.won), 1) AS win_pct
FROM first_objectives f
JOIN matchups m ON m.game_id = f.game_id
GROUP BY f.objective, matchup
ORDER BY matchup, win_pct;
