-- E07 modified: shape by weekday/weekend
SELECT is_weekend,
       ROUND(skewness(speed), 3) AS skew_speed,
       ROUND(kurtosis(speed), 3) AS kurt_speed,
       ROUND(skewness(flow), 3) AS skew_flow,
       ROUND(skewness(occupancy), 3) AS skew_occ
FROM traffic_valid
WHERE flow > 0 AND speed > 0
GROUP BY is_weekend
ORDER BY is_weekend;
