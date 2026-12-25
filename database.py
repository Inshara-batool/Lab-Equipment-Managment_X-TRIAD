
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class Database:
    """Handles all SQLite database operations."""

    def __init__(self, db_path=None):
        project_dir = Path(__file__).resolve().parent

        self.db_path = Path(
            db_path
            if db_path is not None
            else project_dir / "data" / "lab_equipment.db"
        )

        self.schema_path = project_dir / "schema.sql"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self):
        """Open and safely close a database connection."""

        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")

        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self):
        """Execute database changes atomically."""

        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def initialize(self):
        """Initialize the database and enable WAL mode."""

        if not self.schema_path.exists():
            raise FileNotFoundError(
                f"Schema file not found: {self.schema_path}"
            )

        schema = self.schema_path.read_text(encoding="utf-8")

        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(schema)

        print("Database initialized successfully.")

    # ==========================================
    # USER OPERATIONS
    # ==========================================

    def create_user(self, reg_no, full_name, role, password_hash):
        with self.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (
                    reg_no, full_name, role, password_hash
                )
                VALUES (?, ?, ?, ?)
                """,
                (reg_no, full_name, role, password_hash)
            )

            return cursor.lastrowid

    def get_user_by_reg_no(self, reg_no):
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM users
                WHERE reg_no = ?
                """,
                (reg_no,)
            ).fetchone()

            return dict(row) if row else None

    # ==========================================
    # EQUIPMENT OPERATIONS
    # ==========================================

    def add_equipment(self, name, category, total_qty):
        with self.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO equipment (
                    name, category, total_qty, available_qty
                )
                VALUES (?, ?, ?, ?)
                """,
                (name, category, total_qty, total_qty)
            )

            return cursor.lastrowid

    def get_equipment(self, equipment_id):
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM equipment
                WHERE equipment_id = ?
                """,
                (equipment_id,)
            ).fetchone()

            return dict(row) if row else None

    def list_equipment(self):
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM equipment
                ORDER BY name
                """
            ).fetchall()

            return [dict(row) for row in rows]

    def search_equipment(self, search_text):
        pattern = f"%{search_text}%"

        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM equipment
                WHERE name LIKE ?
                   OR category LIKE ?
                ORDER BY name
                """,
                (pattern, pattern)
            ).fetchall()

            return [dict(row) for row in rows]

    def update_equipment(
        self, equipment_id, name, category, total_qty
    ):
        with self.transaction() as conn:
            current = conn.execute(
                """
                SELECT *
                FROM equipment
                WHERE equipment_id = ?
                """,
                (equipment_id,)
            ).fetchone()

            if current is None:
                raise ValueError("Equipment not found.")

            issued_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM issues
                WHERE equipment_id = ?
                  AND return_date IS NULL
                """,
                (equipment_id,)
            ).fetchone()["count"]

            if total_qty < issued_count:
                raise ValueError(
                    "Total quantity cannot be less than "
                    "the number of currently issued items."
                )

            conn.execute(
                """
                UPDATE equipment
                SET name = ?,
                    category = ?,
                    total_qty = ?,
                    available_qty = ?
                WHERE equipment_id = ?
                """,
                (
                    name,
                    category,
                    total_qty,
                    total_qty - issued_count,
                    equipment_id
                )
            )

    def delete_equipment(self, equipment_id):
        with self.transaction() as conn:
            equipment = conn.execute(
                """
                SELECT equipment_id
                FROM equipment
                WHERE equipment_id = ?
                """,
                (equipment_id,)
            ).fetchone()

            if equipment is None:
                raise ValueError("Equipment not found.")

            history = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM issues
                WHERE equipment_id = ?
                """,
                (equipment_id,)
            ).fetchone()["count"]

            if history > 0:
                raise ValueError(
                    "Equipment with issue history cannot be deleted."
                )

            conn.execute(
                """
                DELETE FROM equipment
                WHERE equipment_id = ?
                """,
                (equipment_id,)
            )

    # ==========================================
    # ISSUE RECORD OPERATIONS
    # ==========================================

    def get_issue(self, issue_id):
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM issues
                WHERE issue_id = ?
                """,
                (issue_id,)
            ).fetchone()

            return dict(row) if row else None

    def get_user_issues(self, user_id):
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    i.*,
                    e.name AS equipment_name,
                    e.category
                FROM issues AS i
                JOIN equipment AS e
                    ON i.equipment_id = e.equipment_id
                WHERE i.user_id = ?
                ORDER BY i.issue_date DESC
                """,
                (user_id,)
            ).fetchall()

            return [dict(row) for row in rows]

    def list_issues(self, overdue_only=False):
        query = """
            SELECT
                i.*,
                u.reg_no,
                u.full_name,
                e.name AS equipment_name,
                e.category
            FROM issues AS i
            JOIN users AS u
                ON i.user_id = u.user_id
            JOIN equipment AS e
                ON i.equipment_id = e.equipment_id
        """

        if overdue_only:
            query += """
                WHERE i.return_date IS NULL
                  AND i.due_date < date('now', 'localtime')
            """

        query += " ORDER BY i.issue_date DESC"

        with self.connection() as conn:
            rows = conn.execute(query).fetchall()
            return [dict(row) for row in rows]

    # ==========================================
    # ATOMIC ISSUE AND RETURN OPERATIONS
    # ==========================================

    def issue_item(self, user_id, equipment_id, issue_date, due_date):
        """Issue equipment while enforcing student limits atomically."""

        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError("Invalid student ID.")

        if (
            isinstance(equipment_id, bool)
            or not isinstance(equipment_id, int)
            or equipment_id <= 0
        ):
            raise ValueError("Invalid equipment ID.")

        if not issue_date or not due_date:
            raise ValueError("Issue date and due date are required.")

        with self.transaction() as conn:
            student = conn.execute(
                """
                SELECT user_id
                FROM users
                WHERE user_id = ?
                  AND role = 'student'
                """,
                (user_id,)
            ).fetchone()

            if student is None:
                raise ValueError("Student account not found.")

            active_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM issues
                WHERE user_id = ?
                  AND return_date IS NULL
                """,
                (user_id,)
            ).fetchone()["count"]

            if active_count >= 3:
                raise ValueError(
                    "Student already has three active items."
                )

            overdue_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM issues
                WHERE user_id = ?
                  AND return_date IS NULL
                  AND due_date < ?
                """,
                (user_id, issue_date)
            ).fetchone()["count"]

            if overdue_count > 0:
                raise ValueError(
                    "Student has overdue equipment."
                )

            cursor = conn.execute(
                """
                UPDATE equipment
                SET available_qty = available_qty - 1
                WHERE equipment_id = ?
                  AND available_qty > 0
                """,
                (equipment_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    "Equipment unavailable or not found."
                )

            cursor = conn.execute(
                """
                INSERT INTO issues (
                    user_id, equipment_id, issue_date, due_date
                )
                VALUES (?, ?, ?, ?)
                """,
                (user_id, equipment_id, issue_date, due_date)
            )

            return cursor.lastrowid

    def return_item(self, issue_id, return_date):
        with self.transaction() as conn:
            issue = conn.execute(
                """
                SELECT equipment_id
                FROM issues
                WHERE issue_id = ?
                  AND return_date IS NULL
                """,
                (issue_id,)
            ).fetchone()

            if issue is None:
                raise ValueError(
                    "Issue not found or item already returned."
                )

            cursor = conn.execute(
                """
                UPDATE issues
                SET return_date = ?
                WHERE issue_id = ?
                  AND return_date IS NULL
                """,
                (return_date, issue_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("Item has already been returned.")

            conn.execute(
                """
                UPDATE equipment
                SET available_qty = available_qty + 1
                WHERE equipment_id = ?
                """,
                (issue["equipment_id"],)
            )

    # ==========================================
    # EQUIPMENT REQUEST OPERATIONS
    # ==========================================

    def create_equipment_request(
        self, user_id, equipment_id, request_date=None
    ):
        """Create a pending request for a student."""

        try:
            with self.transaction() as conn:
                student = conn.execute(
                    """
                    SELECT user_id
                    FROM users
                    WHERE user_id = ?
                      AND role = 'student'
                    """,
                    (user_id,)
                ).fetchone()

                if student is None:
                    raise ValueError("Student account not found.")

                equipment = conn.execute(
                    """
                    SELECT equipment_id
                    FROM equipment
                    WHERE equipment_id = ?
                    """,
                    (equipment_id,)
                ).fetchone()

                if equipment is None:
                    raise ValueError("Equipment not found.")

                cursor = conn.execute(
                    """
                    INSERT INTO equipment_requests (
                        user_id, equipment_id, request_date
                    )
                    VALUES (?, ?, COALESCE(?, CURRENT_TIMESTAMP))
                    """,
                    (
                        user_id,
                        equipment_id,
                        request_date
                    )
                )

                return cursor.lastrowid

        except sqlite3.IntegrityError as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise ValueError(
                    "You already have a pending request "
                    "for this equipment."
                ) from exc
            raise

    def get_user_requests(self, user_id):
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    r.*,
                    e.name AS equipment_name,
                    e.category,
                    e.available_qty,
                    e.total_qty
                FROM equipment_requests AS r
                JOIN equipment AS e
                    ON r.equipment_id = e.equipment_id
                WHERE r.user_id = ?
                ORDER BY r.request_date DESC
                """,
                (user_id,)
            ).fetchall()

            return [dict(row) for row in rows]

    def list_equipment_requests(self, status=None):
        """List requests for staff, optionally filtered by status."""

        query = """
            SELECT
                r.*,
                u.reg_no,
                u.full_name,
                e.name AS equipment_name,
                e.category,
                e.available_qty,
                e.total_qty
            FROM equipment_requests AS r
            JOIN users AS u
                ON r.user_id = u.user_id
            JOIN equipment AS e
                ON r.equipment_id = e.equipment_id
        """

        params = ()

        if status is not None:
            if status not in ("pending", "approved", "rejected"):
                raise ValueError("Invalid request status.")

            query += " WHERE r.status = ?"
            params = (status,)

        query += " ORDER BY r.request_date ASC"

        with self.connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def review_equipment_request(
        self,
        request_id,
        staff_id,
        decision,
        reviewed_at,
        decision_note="",
        issue_date=None,
        due_date=None
    ):
        """Review a request atomically."""

        if decision not in ("approved", "rejected"):
            raise ValueError("Invalid request decision.")

        with self.transaction() as conn:
            staff = conn.execute(
                """
                SELECT user_id
                FROM users
                WHERE user_id = ?
                  AND role = 'staff'
                """,
                (staff_id,)
            ).fetchone()

            if staff is None:
                raise ValueError("Staff account not found.")

            request = conn.execute(
                """
                SELECT *
                FROM equipment_requests
                WHERE request_id = ?
                  AND status = 'pending'
                """,
                (request_id,)
            ).fetchone()

            if request is None:
                raise ValueError(
                    "Request not found or already reviewed."
                )

            if decision == "rejected":
                conn.execute(
                    """
                    UPDATE equipment_requests
                    SET status = 'rejected',
                        reviewed_by = ?,
                        reviewed_at = ?,
                        decision_note = ?
                    WHERE request_id = ?
                      AND status = 'pending'
                    """,
                    (
                        staff_id,
                        reviewed_at,
                        decision_note,
                        request_id
                    )
                )

                return {
                    "status": "rejected",
                    "issue_id": None
                }

            if not issue_date or not due_date:
                raise ValueError(
                    "Issue date and due date are required for approval."
                )

            user_id = request["user_id"]
            equipment_id = request["equipment_id"]

            active_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM issues
                WHERE user_id = ?
                  AND return_date IS NULL
                """,
                (user_id,)
            ).fetchone()["count"]

            if active_count >= 3:
                raise ValueError(
                    "Student already has three active items."
                )

            overdue_count = conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM issues
                WHERE user_id = ?
                  AND return_date IS NULL
                  AND due_date < ?
                """,
                (user_id, issue_date)
            ).fetchone()["count"]

            if overdue_count:
                raise ValueError("Student has overdue equipment.")

            stock = conn.execute(
                """
                UPDATE equipment
                SET available_qty = available_qty - 1
                WHERE equipment_id = ?
                  AND available_qty > 0
                """,
                (equipment_id,)
            )

            if stock.rowcount == 0:
                raise ValueError(
                    "Equipment is unavailable. No stock was issued."
                )

            issue = conn.execute(
                """
                INSERT INTO issues (
                    user_id,
                    equipment_id,
                    issue_date,
                    due_date
                )
                VALUES (?, ?, ?, ?)
                """,
                (user_id, equipment_id, issue_date, due_date)
            )

            conn.execute(
                """
                UPDATE equipment_requests
                SET status = 'approved',
                    reviewed_by = ?,
                    reviewed_at = ?,
                    decision_note = ?
                WHERE request_id = ?
                  AND status = 'pending'
                """,
                (
                    staff_id,
                    reviewed_at,
                    decision_note,
                    request_id
                )
            )

            return {
                "status": "approved",
                "issue_id": issue.lastrowid
            }
