-- Same win rates split by year. 2019 only has data from September on.
SELECT c.year,
       f.objective,
       COUNT(*)   AS games,
       SUM(f.won) AS wins,
       ROUND(100.0 * AVG(f.won), 1) AS win_pct
FROM first_objectives f
JOIN clean_games c ON c.game_id = f.game_id
GROUP BY c.year, f.objective
ORDER BY f.objective, c.year;
