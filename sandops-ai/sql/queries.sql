-- Closing stock by branch/product
SELECT b.name, p.name, SUM(CASE WHEN t.transaction_type IN ('outgoing','transfer_out')
  THEN -t.quantity_units ELSE t.quantity_units END) AS closing_stock
FROM stock_transactions t JOIN branches b ON b.id=t.branch_id JOIN products p ON p.id=t.product_id
GROUP BY b.name,p.name;
-- Daily sales revenue
SELECT transaction_date, SUM(total_amount) revenue FROM stock_transactions
WHERE transaction_type='outgoing' GROUP BY transaction_date ORDER BY transaction_date;
-- Vehicle visit history
SELECT v.registration_number, COUNT(*) visits FROM stock_transactions t
JOIN vehicles v ON v.id=t.vehicle_id GROUP BY v.registration_number ORDER BY visits DESC;
-- Sample insert (Branch 1, M-Sand incoming 6 units)
-- INSERT INTO stock_transactions(transaction_date,branch_id,product_id,transaction_type,quantity_units)
-- VALUES('2026-12-26',1,1,'incoming',6);
