-- E07 Shape: skewness and kurtosis
SELECT ROUND(skewness(speed), 3) AS skew_speed,
       ROUND(kurtosis(speed), 3) AS kurt_speed,
       ROUND(skewness(flow), 3) AS skew_flow,
       ROUND(skewness(occupancy), 3) AS skew_occ
FROM traffic_valid
WHERE flow > 0 AND speed > 0;
