
from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class User:
    user_id: Optional[int]
    reg_no: str
    full_name: str
    role: str

    def __post_init__(self):
        if self.role not in ("student", "staff"):
            raise ValueError("Invalid user role.")

    def is_staff(self) -> bool:
        return self.role == "staff"

    def is_student(self) -> bool:
        return self.role == "student"


@dataclass
class Student(User):
    role: str = "student"

    def __post_init__(self):
        if self.role != "student":
            raise ValueError("Student must have student role.")


@dataclass
class LabStaff(User):
    role: str = "staff"

    def __post_init__(self):
        if self.role != "staff":
            raise ValueError("Lab staff must have staff role.")


@dataclass
class Equipment:
    equipment_id: Optional[int]
    name: str
    category: str
    total_qty: int
    available_qty: int

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Equipment name cannot be empty.")

        if not self.category.strip():
            raise ValueError("Equipment category cannot be empty.")

        if self.total_qty < 0:
            raise ValueError("Total quantity cannot be negative.")

        if not 0 <= self.available_qty <= self.total_qty:
            raise ValueError("Invalid available quantity.")

    def is_available(self) -> bool:
        return self.available_qty > 0


@dataclass
class Issue:
    issue_id: Optional[int]
    user_id: int
    equipment_id: int
    issue_date: date
    due_date: date
    return_date: Optional[date] = None

    def __post_init__(self):
        if self.due_date < self.issue_date:
            raise ValueError("Due date cannot precede issue date.")

        if self.return_date is not None:
            if self.return_date < self.issue_date:
                raise ValueError("Return date cannot precede issue date.")

    def is_returned(self) -> bool:
        return self.return_date is not None

    def is_overdue(self, current_date: Optional[date] = None) -> bool:
        if self.is_returned():
            return False

        current_date = current_date or date.today()

        return current_date > self.due_date
