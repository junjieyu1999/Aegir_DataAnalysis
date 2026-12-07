-- Aegir Waterpolo retention analysis: schema (SQLite)
-- All tables use anonymised member IDs. Months are stored as the first day of the month (YYYY-MM-01).

DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS member_months;
DROP TABLE IF EXISTS cash_monthly;

CREATE TABLE members (
    member_id        TEXT PRIMARY KEY,
    member_group     TEXT NOT NULL CHECK (member_group IN ('Current','Masters','Former')),
    age_band         TEXT NOT NULL,          -- age at Sep-26: Under 10, 10-12, 13-15, 16-18, 19+, Unknown
    first_paid_month TEXT,                   -- NULL for members who never paid
    last_paid_month  TEXT,
    months_paid      INTEGER NOT NULL,
    status_sep26     TEXT NOT NULL CHECK (status_sep26 IN ('Paying Sep-26','Stopped','Never paid')),
    exit_noted       TEXT,                   -- 'Left' / 'Quit' if the club noted it, else empty
    family_size      INTEGER                 -- members sharing one parent contact; NULL if unknown
);

CREATE TABLE member_months (
    member_id TEXT NOT NULL REFERENCES members(member_id),
    month     TEXT NOT NULL,                 -- a month in which a payment is marked as paid
    PRIMARY KEY (member_id, month)
);

CREATE TABLE cash_monthly (
    month       TEXT NOT NULL,               -- bank statement month, May-Oct 2026
    direction   TEXT NOT NULL CHECK (direction IN ('in','out')),
    category    TEXT NOT NULL,
    amount_sgd  REAL NOT NULL,
    PRIMARY KEY (month, direction, category)
);

CREATE INDEX idx_mm_month ON member_months(month);
CREATE INDEX idx_members_first ON members(first_paid_month);
