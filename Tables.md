# Night Owl · Analysis tables

All amounts in INR. Week 1 starts 28 September 2026. Queries run in SQLite.

| Question | Result | SQL |
| --- | --- | --- |
| 1. How many **delivered orders** are there after cleaning (all 16 weeks)? | delivered=316981 | `SELECT count(*) AS delivered FROM delivered;` |
| 2. What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities. | position=1, city=Bengaluru, net_gmv=32123771.74<br>position=2, city=Mumbai, net_gmv=29164027.49<br>position=3, city=Gurugram, net_gmv=17017372.66<br>position=4, city=Hyderabad, net_gmv=16815852.52 | `SELECT rank() OVER (ORDER BY sum(gmv - refund) DESC) AS position, city, round(sum(gmv - refund), 2) AS net_gmv FROM post GROUP BY city ORDER BY position;` |
| 3. What **share of orders** since launch are night orders (%)? | night_pct=16.8904 | `SELECT round(100.0 * avg(band = 'Night'), 4) AS night_pct FROM post;` |
| 4. What is the **average order value** (GMV) of night orders and of day orders since launch? | band=Day, aov=575.3<br>band=Night, aov=475.08 | `SELECT band, round(avg(gmv), 2) AS aov FROM post GROUP BY band;` |
| 5. What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch? | band=Day, on_time_pct=66.584<br>band=Night, on_time_pct=80.312 | `SELECT band, round(100.0 * avg(timely), 3) AS on_time_pct FROM post GROUP BY band;` |
| 6. What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)? | band=Day, cm_per_order=97.174<br>band=Night, cm_per_order=-21.522 | `SELECT band, round( (sum(cm) - CASE WHEN band = 'Night' THEN coalesce((SELECT sum(rent) FROM idle), 0) ELSE 0 END) / count(*), 3 ) AS cm_per_order FROM post GROUP BY band;` |
| 7. Which **city** has the most negative contribution margin per night order? | city=Hyderabad, cm_per_order=-52.143 | `SELECT city, round( (sum(cm) - coalesce((SELECT sum(rent) FROM idle i WHERE i.city = p.city), 0)) / count(*), 3 ) AS cm_per_order FROM post p WHERE band = 'Night' GROUP BY city ORDER BY cm_per_order LIMIT 1;` |
| 8. What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more? | repeat_pct=85.7159 | `SELECT round(100.0 * avg(k >= 2), 4) AS repeat_pct FROM ( SELECT customer_id, count(*) AS k FROM post WHERE band = 'Night' GROUP BY customer_id );` |
| 9. What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch? | band=Day, refund_pct=1.8104<br>band=Night, refund_pct=2.7188 | `SELECT band, round(100.0 * sum(refund) / sum(gmv), 4) AS refund_pct FROM post GROUP BY band;` |
| 10. How many **duplicate order rows** did you remove? | duplicates=3702 | `SELECT count(*) - count(DISTINCT order_id) AS duplicates FROM raw;` |
| 11. How many **raw rows** have timestamps stamped in UTC? | utc_rows=102224 | `SELECT sum(utc) AS utc_rows FROM raw;` |
| 12. Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift? | free_delivery=0.746706, control=0.650129, lift_pct=14.855 | `WITH rates AS ( SELECT a.experiment_group AS arm, 1.0 * count(p.order_id) / count(DISTINCT a.customer_id) AS rate FROM assignment a LEFT JOIN post p ON a.customer_id = p.customer_id AND p.band = 'Night' GROUP BY arm ), arms AS ( SELECT max(CASE WHEN arm = 'free_delivery' THEN rate END) AS f, max(CASE WHEN arm = 'control' THEN rate END) AS c FROM rates ) SELECT round(f, 6) AS free_delivery, round(c, 6) AS control, round(100 * (f / c - 1), 4) AS lift_pct FROM arms;` |

## Economics by band

Per order except counts and totals. Rent is the allocated overnight store expense.

| band | orders | gmv | discount | delivery_fee | revenue | rider | pack | rent | cm | total CM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Day | 144383 | 575.3 | 11.73 | 15.0 | 138.99 | 34.81 | 7.0 | 0.0 | 97.17 | 14030313.76 |
| Night | 29343 | 475.08 | 10.84 | 11.58 | 113.71 | 58.0 | 7.0 | 70.23 | -21.52 | -631513.43 |

## Economics by band and city

Per order except counts and totals. Rent is the allocated overnight store expense.

| band | city | orders | gmv | discount | delivery_fee | revenue | rider | pack | rent | cm | total CM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Day | Bengaluru | 48679 | 574.42 | 11.7 | 15.0 | 138.8 | 34.81 | 7.0 | 0.0 | 96.98 | 4721095.36 |
| Day | Gurugram | 25770 | 577.5 | 11.88 | 15.0 | 139.44 | 34.81 | 7.0 | 0.0 | 97.63 | 2515802.12 |
| Day | Hyderabad | 25581 | 575.15 | 11.8 | 15.0 | 138.94 | 34.8 | 7.0 | 0.0 | 97.14 | 2484849.01 |
| Day | Mumbai | 44353 | 575.08 | 11.62 | 15.0 | 138.96 | 34.82 | 7.0 | 0.0 | 97.14 | 4308567.26 |
| Night | Bengaluru | 10070 | 477.32 | 10.74 | 11.75 | 114.39 | 58.0 | 7.0 | 51.16 | -1.77 | -17815.72 |
| Night | Gurugram | 5239 | 471.39 | 10.92 | 11.38 | 112.68 | 58.0 | 7.0 | 98.34 | -50.65 | -265379.95 |
| Night | Hyderabad | 5061 | 478.21 | 11.08 | 11.89 | 114.65 | 58.0 | 7.0 | 101.8 | -52.14 | -263896.17 |
| Night | Mumbai | 8973 | 472.94 | 10.77 | 11.33 | 113.01 | 58.0 | 7.0 | 57.42 | -9.41 | -84421.58 |

## Economics by city and hour

Per order except counts and totals. Rent is the allocated overnight store expense.

| city | hour | orders | gmv | discount | delivery_fee | revenue | rider | pack | rent | cm | total CM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 0 | 4223 | 478.12 | 10.68 | 11.83 | 114.66 | 58.0 | 7.0 | 51.09 | -1.42 | -6003.07 |
| Bengaluru | 1 | 3025 | 474.5 | 10.57 | 11.5 | 113.56 | 58.0 | 7.0 | 51.22 | -2.66 | -8042.33 |
| Bengaluru | 2 | 1807 | 480.28 | 11.36 | 11.87 | 115.03 | 58.0 | 7.0 | 51.06 | -1.03 | -1857.8 |
| Bengaluru | 3 | 1015 | 477.13 | 10.39 | 11.92 | 114.6 | 58.0 | 7.0 | 51.49 | -1.88 | -1912.52 |
| Bengaluru | 6 | 491 | 584.96 | 12.88 | 15.0 | 140.86 | 34.0 | 7.0 | 0.0 | 99.86 | 49030.57 |
| Bengaluru | 7 | 941 | 589.73 | 10.61 | 15.0 | 142.41 | 34.0 | 7.0 | 0.0 | 101.41 | 95423.47 |
| Bengaluru | 8 | 1439 | 570.66 | 11.5 | 15.0 | 138.02 | 34.0 | 7.0 | 0.0 | 97.02 | 139604.65 |
| Bengaluru | 9 | 1995 | 568.29 | 10.72 | 15.0 | 137.67 | 34.0 | 7.0 | 0.0 | 96.67 | 192849.0 |
| Bengaluru | 10 | 2430 | 576.4 | 11.59 | 15.0 | 139.26 | 34.0 | 7.0 | 0.0 | 98.26 | 238767.25 |
| Bengaluru | 11 | 2971 | 569.13 | 11.21 | 15.0 | 137.74 | 34.0 | 7.0 | 0.0 | 96.74 | 287424.64 |
| Bengaluru | 12 | 2884 | 577.8 | 12.35 | 15.0 | 139.4 | 34.0 | 7.0 | 0.0 | 98.4 | 283786.16 |
| Bengaluru | 13 | 2432 | 589.12 | 12.18 | 15.0 | 141.93 | 34.0 | 7.0 | 0.0 | 100.93 | 245452.33 |
| Bengaluru | 14 | 2485 | 583.06 | 12.13 | 15.0 | 140.61 | 34.0 | 7.0 | 0.0 | 99.61 | 247520.48 |
| Bengaluru | 15 | 2402 | 584.81 | 13.19 | 15.0 | 140.76 | 34.0 | 7.0 | 0.0 | 99.76 | 239614.61 |
| Bengaluru | 16 | 2979 | 579.68 | 10.99 | 15.0 | 140.11 | 34.0 | 7.0 | 0.0 | 99.11 | 295251.01 |
| Bengaluru | 17 | 3426 | 568.72 | 10.86 | 15.0 | 137.73 | 34.0 | 7.0 | 0.0 | 96.73 | 331394.34 |
| Bengaluru | 18 | 3881 | 569.34 | 12.38 | 15.0 | 137.53 | 34.0 | 7.0 | 0.0 | 96.53 | 374634.43 |
| Bengaluru | 19 | 4562 | 565.81 | 10.71 | 15.0 | 137.12 | 34.0 | 7.0 | 0.0 | 96.12 | 438507.72 |
| Bengaluru | 20 | 4459 | 571.9 | 11.94 | 15.0 | 138.19 | 34.0 | 7.0 | 0.0 | 97.19 | 433380.81 |
| Bengaluru | 21 | 3945 | 577.19 | 11.94 | 15.0 | 139.36 | 34.0 | 7.0 | 0.0 | 98.36 | 388013.63 |
| Bengaluru | 22 | 3023 | 561.68 | 11.72 | 15.0 | 135.99 | 42.0 | 7.0 | 0.0 | 86.99 | 262974.48 |
| Bengaluru | 23 | 1934 | 584.13 | 12.49 | 15.0 | 140.76 | 42.0 | 7.0 | 0.0 | 91.76 | 177465.79 |
| Gurugram | 0 | 2118 | 470.58 | 11.1 | 11.32 | 112.41 | 58.0 | 7.0 | 98.61 | -51.21 | -108460.5 |
| Gurugram | 1 | 1589 | 469.36 | 10.77 | 11.12 | 112.01 | 58.0 | 7.0 | 97.72 | -50.7 | -80563.65 |
| Gurugram | 2 | 967 | 472.56 | 10.47 | 11.87 | 113.53 | 58.0 | 7.0 | 98.7 | -50.17 | -48516.14 |
| Gurugram | 3 | 565 | 478.14 | 11.46 | 11.5 | 114.17 | 58.0 | 7.0 | 98.45 | -49.27 | -27839.66 |
| Gurugram | 6 | 262 | 575.38 | 13.17 | 15.0 | 138.69 | 34.0 | 7.0 | 0.0 | 97.69 | 25594.23 |
| Gurugram | 7 | 527 | 561.4 | 11.87 | 15.0 | 135.9 | 34.0 | 7.0 | 0.0 | 94.9 | 50010.83 |
| Gurugram | 8 | 730 | 576.05 | 13.6 | 15.0 | 138.74 | 34.0 | 7.0 | 0.0 | 97.74 | 71348.99 |
| Gurugram | 9 | 1052 | 580.13 | 11.02 | 15.0 | 140.2 | 34.0 | 7.0 | 0.0 | 99.2 | 104362.65 |
| Gurugram | 10 | 1283 | 570.93 | 10.38 | 15.0 | 138.32 | 34.0 | 7.0 | 0.0 | 97.32 | 124861.25 |
| Gurugram | 11 | 1559 | 582.37 | 12.35 | 15.0 | 140.4 | 34.0 | 7.0 | 0.0 | 99.4 | 154971.29 |
| Gurugram | 12 | 1597 | 595.6 | 11.15 | 15.0 | 143.58 | 34.0 | 7.0 | 0.0 | 102.58 | 163817.87 |
| Gurugram | 13 | 1279 | 577.92 | 12.09 | 15.0 | 139.48 | 34.0 | 7.0 | 0.0 | 98.48 | 125959.89 |
| Gurugram | 14 | 1295 | 573.77 | 11.57 | 15.0 | 138.68 | 34.0 | 7.0 | 0.0 | 97.68 | 126500.26 |
| Gurugram | 15 | 1308 | 568.19 | 12.48 | 15.0 | 137.26 | 34.0 | 7.0 | 0.0 | 96.26 | 125902.03 |
| Gurugram | 16 | 1642 | 587.95 | 12.53 | 15.0 | 141.59 | 34.0 | 7.0 | 0.0 | 100.59 | 165174.49 |
| Gurugram | 17 | 1837 | 571.7 | 12.51 | 15.0 | 138.02 | 34.0 | 7.0 | 0.0 | 97.02 | 178226.05 |
| Gurugram | 18 | 2135 | 573.01 | 11.8 | 15.0 | 138.47 | 34.0 | 7.0 | 0.0 | 97.47 | 208089.66 |
| Gurugram | 19 | 2301 | 577.65 | 12.08 | 15.0 | 139.42 | 34.0 | 7.0 | 0.0 | 98.42 | 226475.47 |
| Gurugram | 20 | 2281 | 576.83 | 11.97 | 15.0 | 139.27 | 34.0 | 7.0 | 0.0 | 98.27 | 224152.47 |
| Gurugram | 21 | 2071 | 579.46 | 12.05 | 15.0 | 139.83 | 34.0 | 7.0 | 0.0 | 98.83 | 204678.46 |
| Gurugram | 22 | 1593 | 574.58 | 10.26 | 15.0 | 139.15 | 42.0 | 7.0 | 0.0 | 90.15 | 143606.61 |
| Gurugram | 23 | 1018 | 577.98 | 12.34 | 15.0 | 139.44 | 42.0 | 7.0 | 0.0 | 90.44 | 92069.62 |
| Hyderabad | 0 | 2133 | 478.85 | 11.26 | 11.84 | 114.71 | 58.0 | 7.0 | 101.87 | -52.16 | -111261.67 |
| Hyderabad | 1 | 1476 | 476.95 | 11.56 | 11.75 | 114.14 | 58.0 | 7.0 | 102.04 | -52.9 | -78076.87 |
| Hyderabad | 2 | 932 | 479.19 | 10.4 | 12.71 | 115.85 | 58.0 | 7.0 | 101.57 | -50.72 | -47271.86 |
| Hyderabad | 3 | 520 | 477.41 | 10.17 | 10.96 | 113.75 | 58.0 | 7.0 | 101.23 | -52.47 | -27285.78 |
| Hyderabad | 6 | 249 | 570.79 | 14.6 | 15.0 | 137.36 | 34.0 | 7.0 | 0.0 | 96.36 | 23994.37 |
| Hyderabad | 7 | 519 | 590.1 | 10.13 | 15.0 | 142.59 | 34.0 | 7.0 | 0.0 | 101.59 | 52727.21 |
| Hyderabad | 8 | 821 | 563.87 | 12.6 | 15.0 | 136.28 | 34.0 | 7.0 | 0.0 | 95.28 | 78225.42 |
| Hyderabad | 9 | 1046 | 572.04 | 12.19 | 15.0 | 138.17 | 34.0 | 7.0 | 0.0 | 97.17 | 101637.04 |
| Hyderabad | 10 | 1310 | 567.37 | 11.92 | 15.0 | 137.2 | 34.0 | 7.0 | 0.0 | 96.2 | 126021.5 |
| Hyderabad | 11 | 1578 | 569.65 | 11.3 | 15.0 | 137.84 | 34.0 | 7.0 | 0.0 | 96.84 | 152808.44 |
| Hyderabad | 12 | 1548 | 584.54 | 11.98 | 15.0 | 140.96 | 34.0 | 7.0 | 0.0 | 99.96 | 154744.8 |
| Hyderabad | 13 | 1328 | 567.46 | 11.45 | 15.0 | 137.32 | 34.0 | 7.0 | 0.0 | 96.32 | 127917.94 |
| Hyderabad | 14 | 1313 | 572.86 | 10.2 | 15.0 | 138.78 | 34.0 | 7.0 | 0.0 | 97.78 | 128391.64 |
| Hyderabad | 15 | 1246 | 574.54 | 11.95 | 15.0 | 138.77 | 34.0 | 7.0 | 0.0 | 97.77 | 121821.24 |
| Hyderabad | 16 | 1600 | 575.94 | 10.86 | 15.0 | 139.32 | 34.0 | 7.0 | 0.0 | 98.32 | 157307.93 |
| Hyderabad | 17 | 1783 | 570.57 | 12.35 | 15.0 | 137.81 | 34.0 | 7.0 | 0.0 | 96.81 | 172607.76 |
| Hyderabad | 18 | 2012 | 572.51 | 12.49 | 15.0 | 138.21 | 34.0 | 7.0 | 0.0 | 97.21 | 195577.49 |
| Hyderabad | 19 | 2354 | 580.37 | 12.15 | 15.0 | 140.01 | 34.0 | 7.0 | 0.0 | 99.01 | 233065.75 |
| Hyderabad | 20 | 2239 | 575.23 | 12.2 | 15.0 | 138.87 | 34.0 | 7.0 | 0.0 | 97.87 | 219126.48 |
| Hyderabad | 21 | 2079 | 578.66 | 11.55 | 15.0 | 139.77 | 34.0 | 7.0 | 0.0 | 98.77 | 205334.36 |
| Hyderabad | 22 | 1518 | 588.54 | 12.14 | 15.0 | 141.81 | 42.0 | 7.0 | 0.0 | 92.81 | 140884.93 |
| Hyderabad | 23 | 1038 | 571.42 | 11.13 | 15.0 | 138.26 | 42.0 | 7.0 | 0.0 | 89.26 | 92654.69 |
| Mumbai | 0 | 3807 | 473.91 | 10.14 | 11.25 | 113.28 | 58.0 | 7.0 | 57.5 | -9.23 | -35121.17 |
| Mumbai | 1 | 2706 | 472.81 | 11.1 | 11.39 | 112.97 | 58.0 | 7.0 | 57.37 | -9.4 | -25445.6 |
| Mumbai | 2 | 1597 | 468.44 | 11.35 | 11.26 | 111.82 | 58.0 | 7.0 | 57.24 | -10.43 | -16649.5 |
| Mumbai | 3 | 863 | 477.39 | 11.43 | 11.65 | 114.16 | 58.0 | 7.0 | 57.51 | -8.35 | -7205.31 |
| Mumbai | 6 | 405 | 581.27 | 12.5 | 15.0 | 140.13 | 34.0 | 7.0 | 0.0 | 99.13 | 40147.92 |
| Mumbai | 7 | 935 | 563.1 | 11.09 | 15.0 | 136.44 | 34.0 | 7.0 | 0.0 | 95.44 | 89237.98 |
| Mumbai | 8 | 1307 | 573.95 | 11.47 | 15.0 | 138.74 | 34.0 | 7.0 | 0.0 | 97.74 | 127752.24 |
| Mumbai | 9 | 1810 | 574.2 | 11.99 | 15.0 | 138.69 | 34.0 | 7.0 | 0.0 | 97.69 | 176815.73 |
| Mumbai | 10 | 2230 | 576.8 | 12.41 | 15.0 | 139.17 | 34.0 | 7.0 | 0.0 | 98.17 | 218911.78 |
| Mumbai | 11 | 2655 | 573.24 | 11.5 | 15.0 | 138.58 | 34.0 | 7.0 | 0.0 | 97.58 | 259084.88 |
| Mumbai | 12 | 2713 | 575.37 | 11.61 | 15.0 | 139.03 | 34.0 | 7.0 | 0.0 | 98.03 | 265949.84 |
| Mumbai | 13 | 2152 | 577.62 | 11.1 | 15.0 | 139.63 | 34.0 | 7.0 | 0.0 | 98.63 | 212260.85 |
| Mumbai | 14 | 2252 | 581.74 | 11.64 | 15.0 | 140.42 | 34.0 | 7.0 | 0.0 | 99.42 | 223897.46 |
| Mumbai | 15 | 2270 | 575.63 | 11.6 | 15.0 | 139.09 | 34.0 | 7.0 | 0.0 | 98.09 | 222656.8 |
| Mumbai | 16 | 2710 | 574.59 | 11.16 | 15.0 | 138.95 | 34.0 | 7.0 | 0.0 | 97.95 | 265456.9 |
| Mumbai | 17 | 3153 | 567.03 | 11.77 | 15.0 | 137.16 | 34.0 | 7.0 | 0.0 | 96.16 | 303183.69 |
| Mumbai | 18 | 3544 | 567.91 | 11.46 | 15.0 | 137.42 | 34.0 | 7.0 | 0.0 | 96.42 | 341707.4 |
| Mumbai | 19 | 4038 | 578.2 | 11.83 | 15.0 | 139.6 | 34.0 | 7.0 | 0.0 | 98.6 | 398154.38 |
| Mumbai | 20 | 4029 | 579.49 | 11.54 | 15.0 | 139.95 | 34.0 | 7.0 | 0.0 | 98.95 | 398659.63 |
| Mumbai | 21 | 3618 | 575.62 | 11.47 | 15.0 | 139.11 | 34.0 | 7.0 | 0.0 | 98.11 | 354973.39 |
| Mumbai | 22 | 2699 | 577.4 | 11.53 | 15.0 | 139.49 | 42.0 | 7.0 | 0.0 | 90.49 | 244238.79 |
| Mumbai | 23 | 1833 | 577.15 | 12.26 | 15.0 | 139.28 | 42.0 | 7.0 | 0.0 | 90.28 | 165477.6 |

## Assignment effects

Per assigned user unless specified. Percentage differences in points. Two-sided normal tests with independent users and delta-method errors for ratios.

50/50 split check p = 0.339. Relative lift 14.855% (95% log-ratio interval 10.09% to 19.83%). Controlling for signup age, city and pre-launch orders gives 0.09683 extra orders per user (95% HC1 interval 0.06721 to 0.12646).

| Measure | Control | Free | Difference | 95% low | 95% high | p |
| --- | --- | --- | --- | --- | --- | --- |
| Bengaluru % | 34.05894 | 34.38715 | 0.3282 | -0.57934 | 1.23575 | 0.478 |
| Gurugram % | 18.17051 | 17.67466 | -0.49585 | -1.2295 | 0.2378 | 0.185 |
| Hyderabad % | 17.84997 | 17.66518 | -0.18478 | -0.91579 | 0.54622 | 0.62 |
| Mumbai % | 29.92058 | 30.27301 | 0.35243 | -0.52493 | 1.22979 | 0.431 |
| Signup age, days | 256.5688 | 253.61717 | -2.95163 | -5.16138 | -0.74188 | 0.00884 |
| Pre orders | 3.41412 | 3.40757 | -0.00655 | -0.06483 | 0.05173 | 0.826 |
| Pre GMV | 1972.91063 | 1961.77944 | -11.13119 | -46.18791 | 23.92554 | 0.534 |
| Night conversion % | 21.17501 | 21.52811 | 0.3531 | -0.43074 | 1.13694 | 0.377 |
| Night orders | 0.65013 | 0.74671 | 0.09658 | 0.06696 | 0.12619 | 1.64e-10 |
| Orders / night buyer | 3.07027 | 3.46852 | 0.39825 | 0.32915 | 0.46735 | 1.36e-29 |
| Night AOV | 474.54272 | 475.53594 | 0.99322 | -4.20656 | 6.19299 | 0.708 |
| Night CM / order | -8.31492 | -32.91367 | -24.59875 | -26.1694 | -23.02809 | 6.34e-207 |
| Night allocated CM | -5.40577 | -24.57683 | -19.17106 | -20.49995 | -17.84216 | 6.92e-176 |
| Night variable CM | 40.29844 | 27.82105 | -12.47739 | -14.15543 | -10.79935 | 4.11e-48 |
| All hours variable CM | 371.83566 | 364.37063 | -7.46503 | -13.77204 | -1.15802 | 0.0203 |
| Day orders | 3.4213 | 3.45393 | 0.03263 | -0.02598 | 0.09124 | 0.275 |
| Week 1 | 0.07937 | 0.1084 | 0.02903 | 0.02224 | 0.03582 | 5.44e-17 |
| Week 2 | 0.07889 | 0.10034 | 0.02145 | 0.01491 | 0.02799 | 1.29e-10 |
| Week 3 | 0.08511 | 0.09536 | 0.01025 | 0.00365 | 0.01685 | 0.00233 |
| Week 4 | 0.07904 | 0.09044 | 0.0114 | 0.00511 | 0.01769 | 0.000378 |
| Week 5 | 0.08014 | 0.0883 | 0.00817 | 0.00185 | 0.01448 | 0.0112 |
| Week 6 | 0.08148 | 0.09167 | 0.01019 | 0.00381 | 0.01657 | 0.00174 |
| Week 7 | 0.08186 | 0.08797 | 0.00611 | -0.00031 | 0.01253 | 0.0619 |
| Week 8 | 0.08425 | 0.08423 | -2e-05 | -0.00632 | 0.00627 | 0.994 |
| Late minus early, weekly | 0.00133 | -0.01059 | -0.01192 | -0.01593 | -0.00792 | 5.43e-09 |

## Day activity by observed night adoption

| Night buyer | before | after |
| --- | --- | --- |
| False | 3.399 | 3.437 |
| True | 3.454 | 3.439 |

## Four-week night forecast

Weekly observations in order are [3946, 3766, 3791, 3560, 3538, 3637, 3567, 3538]. The trailing four-week average predicts 3,570 orders per week and 14,280 over the next month. Rolling one-step mean absolute error over weeks 5–8 was 89.1 orders, compared with 55.0 using the previous week alone. Using the latest week gives the lower-error baseline of 3,538 per week, or 14,152 for four weeks. Only four holdouts are available. A fee or coverage change invalidates this baseline.
