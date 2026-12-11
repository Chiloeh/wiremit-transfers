-- Fictional records. Customer 3 has a saved recipient and no transfers.
INSERT INTO customers (id, name) VALUES
    (1, 'Tari Demo'), (2, 'Lebo Demo'), (3, 'Kuda Demo');

INSERT INTO recipients (id, customer_id, name) VALUES
    (1, 1, 'Rudo Demo'), (2, 1, 'Anele Demo'),
    (3, 2, 'Tino Demo'), (4, 3, 'Nala Demo');

INSERT INTO transfers
    (id, customer_id, recipient_id, amount_cents, fee_cents, total_cents, status, created_at)
VALUES
    (1, 1, 1, 1000, 200, 1200, 'PENDING', datetime('now', '-2 hours')),
    (2, 1, 2, 5000, 200, 5200, 'PENDING', datetime('now', '-5 minutes')),
    (3, 2, 3, 10000, 300, 10300, 'PAID', datetime('now', 'start of month')),
    (4, 1, 1, 100000, 3000, 103000, 'PAID', datetime('now', 'start of month')),
    (5, 2, 3, 6667, 200, 6867, 'FAILED', datetime('now', '-2 days')),
    (6, 1, 2, 2000, 200, 2200, 'CANCELLED', datetime('now', '-3 days')),
    (7, 1, 1, 7500, 225, 7725, 'PAID', datetime('now', '-4 days')),
    (8, 2, 3, 20000, 600, 20600, 'PENDING', datetime('now', '-6 hours')),
    (9, 2, 3, 15000, 450, 15450, 'PAID', datetime('now', 'start of month', '-1 day')),
    (10, 1, 2, 2500, 200, 2700, 'FAILED', datetime('now', 'start of month', '-2 days'));
