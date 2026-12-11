-- (a) Pending for more than one hour, oldest first.
SELECT t.id, c.name AS customer, r.name AS recipient, t.created_at
FROM transfers AS t
JOIN customers AS c ON c.id = t.customer_id
JOIN recipients AS r ON r.id = t.recipient_id
WHERE t.status = 'PENDING' AND t.created_at < datetime('now', '-1 hour')
ORDER BY t.created_at, t.id;

-- (b) This UTC calendar month's settled volume and fees, including zero totals.
SELECT c.id, c.name,
       printf('%.2f', coalesce(sum(t.amount_cents), 0) / 100.0) AS amount_usd,
       printf('%.2f', coalesce(sum(t.fee_cents), 0) / 100.0) AS fees_usd
FROM customers AS c
LEFT JOIN transfers AS t ON t.customer_id = c.id
    AND t.status = 'PAID'
    AND t.created_at >= datetime('now', 'start of month')
    AND t.created_at < datetime('now', 'start of month', '+1 month')
GROUP BY c.id, c.name
ORDER BY coalesce(sum(t.amount_cents), 0) DESC, c.id;

-- (c) Customers who have never initiated any transfer.
SELECT c.id, c.name
FROM customers AS c
WHERE NOT EXISTS (SELECT 1 FROM transfers AS t WHERE t.customer_id = c.id)
ORDER BY c.id;
