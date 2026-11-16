-- C09 Congestion episodes: frequency and duration
SELECT sensor_id, COUNT(*) AS n_episodes,
       ROUND(AVG(duration_min), 1) AS avg_min,
       MAX(duration_min) AS max_min
FROM episodes
GROUP BY sensor_id
HAVING COUNT(*) >= 10
ORDER BY n_episodes DESC
LIMIT 20;
