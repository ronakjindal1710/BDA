-- C10 modified: congestion share by flow bucket
SELECT CASE WHEN flow = 0 THEN '0'
            WHEN flow < 500 THEN '1-499'
            WHEN flow < 1000 THEN '500-999'
            WHEN flow < 2000 THEN '1000-1999'
            WHEN flow < 4000 THEN '2000-3999'
            ELSE '4000+' END AS flow_bucket,
       COUNT(*) AS n,
       ROUND(100 * AVG(CASE WHEN level IN ('moderate','heavy') THEN 1.0 ELSE 0.0 END), 2) AS pct_congested
FROM congestion
GROUP BY 1
ORDER BY 1;
