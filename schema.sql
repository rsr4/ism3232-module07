

CREATE TABLE IF NOT EXISTS member_accounts (
    member_id TEXT PRIMARY KEY NOT NULL,
    display_name TEXT NOT NULL,
    plan_name TEXT NOT NULL,
    account_status TEXT NOT NULL CHECK (account_status IN ('active', 'paused'))
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_id TEXT PRIMARY KEY NOT NULL,
    member_id TEXT NOT NULL REFERENCES member_accounts(member_id),
    due_date TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    billing_status TEXT NOT NULL CHECK (billing_status IN ('open', 'paid'))
);

CREATE TABLE IF NOT EXISTS change_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id TEXT NOT NULL REFERENCES invoices(invoice_id),
    original_due_date TEXT NOT NULL,
    proposed_due_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO member_accounts
    (member_id, display_name, plan_name, account_status)
VALUES
    ('M101', 'Jordan Lee', 'Basic', 'active'),
    ('M102', 'Sam Rivera', 'Plus', 'active'),
    ('M103', 'Casey Patel', 'Basic', 'paused'),
    ('M104', 'Avery Brown', 'Plus', 'active'),
    ('M105', 'Morgan Chen', 'Basic', 'active');

INSERT OR IGNORE INTO invoices
    (invoice_id, member_id, due_date, amount_cents, billing_status)
VALUES
    ('INV-101', 'M101', '2026-12-05', 4500, 'open'),
    ('INV-102', 'M102', '2026-11-05', 6500, 'paid'),
    ('INV-103', 'M102', '2026-12-05', 6500, 'open'),
    ('INV-104', 'M103', '2026-10-05', 4500, 'paid'),
    ('INV-105', 'M104', '2026-12-15', 6500, 'open'),
    ('INV-106', 'M105', '2026-12-15', 4500, 'open');