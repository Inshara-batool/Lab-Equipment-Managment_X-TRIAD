
PRAGMA foreign_keys = ON;

-- USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    reg_no TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL
        CHECK (role IN ('student', 'staff')),
    password_hash TEXT NOT NULL
);

-- EQUIPMENT TABLE
CREATE TABLE IF NOT EXISTS equipment (
    equipment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    total_qty INTEGER NOT NULL CHECK (total_qty >= 0),
    available_qty INTEGER NOT NULL
        CHECK (
            available_qty >= 0
            AND available_qty <= total_qty
        )
);

-- ISSUES TABLE
CREATE TABLE IF NOT EXISTS issues (
    issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    equipment_id INTEGER NOT NULL,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT DEFAULT NULL,

    FOREIGN KEY (user_id)
        REFERENCES users(user_id),

    FOREIGN KEY (equipment_id)
        REFERENCES equipment(equipment_id)
);

-- INDEXES
CREATE INDEX IF NOT EXISTS idx_issues_user_id
ON issues(user_id);

CREATE INDEX IF NOT EXISTS idx_issues_equipment_id
ON issues(equipment_id);

CREATE INDEX IF NOT EXISTS idx_issues_due_date
ON issues(due_date);

CREATE TABLE IF NOT EXISTS equipment_requests (
    request_id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL,
    equipment_id INTEGER NOT NULL,

    request_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),

    reviewed_by INTEGER,
    reviewed_at TEXT,

    decision_note TEXT,

    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (equipment_id) REFERENCES equipment(equipment_id),
    FOREIGN KEY (reviewed_by) REFERENCES users(user_id)
);

CREATE INDEX IF NOT EXISTS idx_requests_user
ON equipment_requests(user_id);

CREATE INDEX IF NOT EXISTS idx_requests_status
ON equipment_requests(status);

CREATE UNIQUE INDEX IF NOT EXISTS idx_one_pending_request
ON equipment_requests(user_id, equipment_id)
WHERE status = 'pending';