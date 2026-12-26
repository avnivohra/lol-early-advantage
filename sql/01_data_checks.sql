-- Checks on the raw tables. The rules in 02_clean_games.sql come from these.

-- Games that don't have 10 players, 2 teams and 5 winning players
SELECT game_id,
       COUNT(*)                AS players,
       COUNT(DISTINCT team_id) AS teams,
       SUM(win)                AS winners
FROM game_players_stats
GROUP BY game_id
HAVING players <> 10 OR teams <> 2 OR winners <> 5;

-- Longest games in minutes. Some are listed as lasting weeks.
SELECT game_id, MAX(game_length) / 60.0 AS minutes
FROM game_players_stats
GROUP BY game_id
ORDER BY minutes DESC
LIMIT 15;

-- Events that happen before the game starts
SELECT event_type, COUNT(*) AS events
FROM game_events
WHERE timestamp < 0
GROUP BY event_type;

-- Events with no killer recorded
SELECT event_type,
       COUNT(*) AS events,
       ROUND(100.0 * SUM(killer_id IS NULL) / COUNT(*), 1) AS pct_no_killer
FROM game_events
GROUP BY event_type
ORDER BY events DESC;
