
from datetime import date, datetime, timedelta
import secrets
import sqlite3

from database import Database
from security import make_hash, check_password


class LabEquipmentService:
    """Implements authentication and laboratory business rules."""

    MAX_ACTIVE_ISSUES = 3
    ISSUE_PERIOD_DAYS = 7

    def __init__(self, database=None):
        self.db = database or Database()
        self.sessions = {}

    # ==========================================
    # AUTHENTICATION
    # ==========================================

    def register_user(self, reg_no, full_name, role, password):
        if not all(
            isinstance(v, str)
            for v in (reg_no, full_name, role, password)
        ):
            raise ValueError("Invalid registration details.")

        reg_no = reg_no.strip()
        full_name = full_name.strip()
        role = role.strip().lower()

        if not reg_no or not full_name or not password:
            raise ValueError("All fields are required.")

        if role not in ("student", "staff"):
            raise ValueError("Invalid user role.")

        password_hash = make_hash(password)

        return self.db.create_user(
            reg_no, full_name, role, password_hash
        )

    def login(self, reg_no, password):
        if not isinstance(reg_no, str) or not isinstance(password, str):
            raise ValueError("Invalid login details.")

        user = self.db.get_user_by_reg_no(reg_no.strip())

        if not user or not check_password(
            password, user["password_hash"]
        ):
            raise ValueError("Invalid registration number or password.")

        token = secrets.token_urlsafe(32)

        self.sessions[token] = {
            "user_id": user["user_id"],
            "role": user["role"],
            "reg_no": user["reg_no"],
            "full_name": user["full_name"]
        }

        return {
            "token": token,
            "user": {
                "user_id": user["user_id"],
                "reg_no": user["reg_no"],
                "full_name": user["full_name"],
                "role": user["role"]
            }
        }

    def logout(self, token):
        if token not in self.sessions:
            raise ValueError("Invalid or expired session.")

        del self.sessions[token]

        return {"message": "Logged out successfully."}

    def _get_session(self, token):
        session = self.sessions.get(token)

        if not session:
            raise PermissionError("Login required.")

        return session

    def _require_staff(self, token):
        session = self._get_session(token)

        if session["role"] != "staff":
            raise PermissionError("Staff access required.")

        return session

    def _require_student(self, token):
        session = self._get_session(token)

        if session["role"] != "student":
            raise PermissionError("Student access required.")

        return session

    # ==========================================
    # EQUIPMENT OPERATIONS
    # ==========================================

    def list_equipment(self, token):
        self._get_session(token)
        return self.db.list_equipment()

    def search_equipment(self, token, search_text):
        self._get_session(token)

        if not isinstance(search_text, str):
            raise ValueError("Invalid search text.")

        return self.db.search_equipment(search_text.strip())

    def add_equipment(self, token, name, category, total_qty):
        self._require_staff(token)

        name = name.strip() if isinstance(name, str) else ""
        category = category.strip() if isinstance(category, str) else ""

        if not name or not category:
            raise ValueError("Name and category are required.")

        if isinstance(total_qty, bool) or not isinstance(total_qty, int):
            raise ValueError("Quantity must be an integer.")

        if total_qty <= 0:
            raise ValueError("Quantity must be greater than zero.")

        return self.db.add_equipment(name, category, total_qty)

    def update_equipment(
        self, token, equipment_id, name, category, total_qty
    ):
        self._require_staff(token)

        if (
            isinstance(equipment_id, bool)
            or not isinstance(equipment_id, int)
            or equipment_id <= 0
        ):
            raise ValueError("Invalid equipment ID.")

        name = name.strip() if isinstance(name, str) else ""
        category = category.strip() if isinstance(category, str) else ""

        if not name or not category:
            raise ValueError("Name and category are required.")

        if isinstance(total_qty, bool) or not isinstance(total_qty, int):
            raise ValueError("Quantity must be an integer.")

        if total_qty <= 0:
            raise ValueError("Quantity must be greater than zero.")

        self.db.update_equipment(
            equipment_id, name, category, total_qty
        )

        return {"message": "Equipment updated successfully."}

    def delete_equipment(self, token, equipment_id):
        self._require_staff(token)

        if (
            isinstance(equipment_id, bool)
            or not isinstance(equipment_id, int)
            or equipment_id <= 0
        ):
            raise ValueError("Invalid equipment ID.")

        try:
            self.db.delete_equipment(equipment_id)
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                "Equipment with issue history cannot be deleted."
            ) from exc

        return {"message": "Equipment deleted successfully."}

    # ==========================================
    # STUDENT EQUIPMENT REQUESTS
    # ==========================================

    def request_equipment(self, token, equipment_id):
        session = self._require_student(token)

        if (
            isinstance(equipment_id, bool)
            or not isinstance(equipment_id, int)
            or equipment_id <= 0
        ):
            raise ValueError("Invalid equipment ID.")

        equipment = self.db.list_equipment()

        selected = next(
            (
                item for item in equipment
                if item["equipment_id"] == equipment_id
            ),
            None
        )

        if selected is None:
            raise ValueError("Equipment not found.")

        if selected["available_qty"] <= 0:
            raise ValueError("Equipment is currently unavailable.")

        request_date = datetime.now().isoformat(timespec="seconds")

        try:
            request_id = self.db.create_equipment_request(
                session["user_id"],
                equipment_id,
                request_date
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                "You already have a pending request for this equipment."
            ) from exc

        return {
            "request_id": request_id,
            "message": "Equipment request submitted successfully."
        }

    def my_requests(self, token):
        session = self._require_student(token)
        return self.db.get_user_requests(session["user_id"])

    # ==========================================
    # STAFF REQUEST MANAGEMENT
    # ==========================================

    def list_requests(self, token, status="pending"):
        self._require_staff(token)

        if not isinstance(status, str):
            raise ValueError("Invalid request status.")

        status = status.strip().lower()

        if status not in ("pending", "approved", "rejected", "all"):
            raise ValueError("Invalid request status.")

        if status == "all":
            status = None

        return self.db.list_equipment_requests(status)

    def review_request(
        self, token, request_id, decision, decision_note=""
    ):
        session = self._require_staff(token)

        if (
            isinstance(request_id, bool)
            or not isinstance(request_id, int)
            or request_id <= 0
        ):
            raise ValueError("Invalid request ID.")

        if not isinstance(decision, str):
            raise ValueError("Invalid review decision.")

        decision = decision.strip().lower()

        if decision not in ("approved", "rejected"):
            raise ValueError("Decision must be approved or rejected.")

        if not isinstance(decision_note, str):
            raise ValueError("Invalid decision note.")

        reviewed_at = datetime.now().isoformat(timespec="seconds")

        issue_date = date.today()
        due_date = issue_date + timedelta(
            days=self.ISSUE_PERIOD_DAYS
        )

        result = self.db.review_equipment_request(
            request_id,
            session["user_id"],
            decision,
            reviewed_at,
            decision_note.strip(),
            issue_date.isoformat(),
            due_date.isoformat()
        )

        return {
            "message": (
                "Request approved and equipment issued successfully."
                if decision == "approved"
                else "Equipment request rejected."
            ),
            "result": result
        }

    # ==========================================
    # STUDENT ISSUE RECORDS
    # ==========================================

    def my_issues(self, token):
        session = self._require_student(token)
        return self.db.get_user_issues(session["user_id"])

    # ==========================================
    # STAFF ISSUE AND RETURN OPERATIONS
    # ==========================================

    def issue_item(self, token, student_id, equipment_id):
        self._require_staff(token)

        if (
            isinstance(student_id, bool)
            or not isinstance(student_id, int)
            or student_id <= 0
        ):
            raise ValueError("Invalid student ID.")

        if (
            isinstance(equipment_id, bool)
            or not isinstance(equipment_id, int)
            or equipment_id <= 0
        ):
            raise ValueError("Invalid equipment ID.")

        with self.db.connection() as conn:
            student_row = conn.execute(
                """
                SELECT *
                FROM users
                WHERE user_id = ? AND role = 'student'
                """,
                (student_id,)
            ).fetchone()

        if student_row is None:
            raise ValueError("Student not found.")

        today = date.today()

        active = self.db.get_user_issues(student_id)
        active = [
            issue for issue in active
            if issue["return_date"] is None
        ]

        if len(active) >= self.MAX_ACTIVE_ISSUES:
            raise ValueError("Student already has three active items.")

        overdue = [
            issue for issue in active
            if date.fromisoformat(issue["due_date"]) < today
        ]

        if overdue:
            raise ValueError("Student has overdue equipment.")

        issue_id = self.db.issue_item(
            student_id,
            equipment_id,
            today.isoformat(),
            (today + timedelta(days=self.ISSUE_PERIOD_DAYS)).isoformat()
        )

        return {"issue_id": issue_id}

    def return_item(self, token, issue_id):
        self._require_staff(token)

        if (
            isinstance(issue_id, bool)
            or not isinstance(issue_id, int)
            or issue_id <= 0
        ):
            raise ValueError("Invalid issue ID.")

        return_date = date.today().isoformat()

        self.db.return_item(issue_id, return_date)

        return {"message": "Equipment returned successfully."}

    # ==========================================
    # STAFF ISSUE RECORDS
    # ==========================================

    def list_issues(self, token, overdue_only=False):
        self._require_staff(token)
        return self.db.list_issues(overdue_only)
