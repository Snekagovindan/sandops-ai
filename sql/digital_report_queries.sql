-- SandOps digital report queries (SQLite, table: entries)
-- amount_paid IS NULL means payment pending (blank amount in the notebook).
-- Prices: P-Sand Rs 5900, M-Sand Rs 5300, Local M-Sand Rs 4800 per unit.

-- 1. Paid entries only (search box: Paid)
SELECT * FROM entries WHERE amount_paid IS NOT NULL
ORDER BY report_date DESC, serial_no;

-- 2. Pending entries only (search box: Pending)
SELECT * FROM entries WHERE amount_paid IS NULL
ORDER BY report_date DESC, serial_no;

-- 3. Search one vehicle across all dates (partial number works)
SELECT report_date, entry_time, vehicle_number, product_code,
       quantity_units, amount_paid
FROM entries WHERE vehicle_number LIKE '%TN54AB%'
ORDER BY report_date, serial_no;

-- 4. One day's digital report
SELECT serial_no, entry_time, vehicle_number, product_code, quantity_units,
       COALESCE(amount_paid,
         quantity_units * CASE product_code WHEN 'P' THEN 5900
                                            WHEN 'M' THEN 5300 ELSE 4800 END) AS amount,
       CASE WHEN amount_paid IS NULL THEN 'Pending' ELSE 'Paid' END AS payment
FROM entries WHERE report_date = '2026-11-13'
ORDER BY serial_no;

-- 5. Daily totals: vehicles, units by product, paid and pending amount
SELECT report_date,
       COUNT(*) AS vehicles,
       ROUND(SUM(CASE WHEN product_code='P' THEN quantity_units ELSE 0 END),2) AS p_sand_units,
       ROUND(SUM(CASE WHEN product_code='L' THEN quantity_units ELSE 0 END),2) AS local_m_sand_units,
       ROUND(SUM(CASE WHEN product_code='M' THEN quantity_units ELSE 0 END),2) AS m_sand_units,
       COALESCE(SUM(amount_paid),0) AS amount_paid,
       SUM(CASE WHEN amount_paid IS NULL THEN
             quantity_units * CASE product_code WHEN 'P' THEN 5900
                                                WHEN 'M' THEN 5300 ELSE 4800 END
           ELSE 0 END) AS amount_pending,
       SUM(amount_paid IS NULL) AS pending_entries
FROM entries GROUP BY report_date ORDER BY report_date;

-- 6. Pending balance by vehicle (who still has to pay, and how much)
SELECT vehicle_number, COUNT(*) AS pending_trips,
       SUM(quantity_units * CASE product_code WHEN 'P' THEN 5900
                                              WHEN 'M' THEN 5300 ELSE 4800 END) AS pending_amount
FROM entries WHERE amount_paid IS NULL
GROUP BY vehicle_number ORDER BY pending_amount DESC;

-- 7. Busiest hours (vehicles per hour)
SELECT substr(entry_time,1,2) AS hour, COUNT(*) AS vehicles
FROM entries GROUP BY hour ORDER BY vehicles DESC;
