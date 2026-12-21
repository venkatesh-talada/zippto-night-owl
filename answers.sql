SELECT count(*) AS delivered
FROM delivered;

SELECT rank() OVER (ORDER BY sum(gmv - refund) DESC) AS position,
       city, round(sum(gmv - refund), 2) AS net_gmv
FROM post
GROUP BY city
ORDER BY position;

SELECT round(100.0 * avg(band = 'Night'), 4) AS night_pct
FROM post;

SELECT band, round(avg(gmv), 2) AS aov
FROM post
GROUP BY band;

SELECT band, round(100.0 * avg(timely), 3) AS on_time_pct
FROM post
GROUP BY band;

SELECT band, round(
    (sum(cm) - CASE WHEN band = 'Night'
        THEN coalesce((SELECT sum(rent) FROM idle), 0)
        ELSE 0 END) / count(*), 3
) AS cm_per_order
FROM post
GROUP BY band;

SELECT city, round(
    (sum(cm) - coalesce((SELECT sum(rent) FROM idle i WHERE i.city = p.city), 0))
    / count(*), 3
) AS cm_per_order
FROM post p
WHERE band = 'Night'
GROUP BY city
ORDER BY cm_per_order
LIMIT 1;

SELECT round(100.0 * avg(k >= 2), 4) AS repeat_pct
FROM (
    SELECT customer_id, count(*) AS k
    FROM post
    WHERE band = 'Night'
    GROUP BY customer_id
);

SELECT band, round(100.0 * sum(refund) / sum(gmv), 4) AS refund_pct
FROM post
GROUP BY band;

SELECT count(*) - count(DISTINCT order_id) AS duplicates
FROM raw;

SELECT sum(utc) AS utc_rows
FROM raw;

WITH rates AS (
    SELECT a.experiment_group AS arm,
           1.0 * count(p.order_id) / count(DISTINCT a.customer_id) AS rate
    FROM assignment a
    LEFT JOIN post p ON a.customer_id = p.customer_id AND p.band = 'Night'
    GROUP BY arm
), arms AS (
    SELECT max(CASE WHEN arm = 'free_delivery' THEN rate END) AS f,
           max(CASE WHEN arm = 'control' THEN rate END) AS c
    FROM rates
)
SELECT round(f, 6) AS free_delivery,
       round(c, 6) AS control,
       round(100 * (f / c - 1), 4) AS lift_pct
FROM arms;
