-- C09 modified: episode duration histogram
SELECT duration_min, COUNT(*) AS n_episodes
FROM episodes
GROUP BY duration_min
ORDER BY duration_min;
