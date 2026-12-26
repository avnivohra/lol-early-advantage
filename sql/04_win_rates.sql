-- Win rate for the team that got each objective first
SELECT objective,
       COUNT(*)                        AS games,
       SUM(won)                        AS wins,
       ROUND(100.0 * AVG(won), 1)      AS win_pct,
       ROUND(AVG(seconds) / 60.0, 1)   AS avg_minute
FROM first_objectives
GROUP BY objective
ORDER BY win_pct;
