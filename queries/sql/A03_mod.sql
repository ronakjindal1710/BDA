-- A03 modified: readings with a real positive speed and vehicles present
SELECT ROUND(AVG(speed), 2) AS avg_speed_positive,
       COUNT(*) AS n
FROM traffic_valid
WHERE flow > 0 AND speed > 0;
