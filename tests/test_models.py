
import unittest
from datetime import date

from models import User, Student, LabStaff, Equipment, Issue


class TestModels(unittest.TestCase):

    def test_user_creation(self):
        user = User(
            1, "BSE-001", "Test Student", "student"
        )

        self.assertTrue(user.is_student())
        self.assertFalse(user.is_staff())

    def test_student_creation(self):
        student = Student(
            1, "BSE-001", "Test Student"
        )

        self.assertEqual(student.role, "student")

    def test_staff_creation(self):
        staff = LabStaff(
            2, "STAFF-001", "Lab Administrator"
        )

        self.assertTrue(staff.is_staff())

    def test_invalid_role(self):
        with self.assertRaises(ValueError):
            User(1, "BSE-001", "Test User", "admin")

    def test_equipment_creation(self):
        equipment = Equipment(
            1, "Arduino Uno", "Microcontroller", 10, 5
        )

        self.assertTrue(equipment.is_available())

    def test_invalid_equipment_quantity(self):
        with self.assertRaises(ValueError):
            Equipment(
                1, "Arduino", "Electronics", 5, 10
            )

    def test_issue_creation(self):
        issue = Issue(
            1, 1, 1,
            date(2026, 12, 1),
            date(2026, 12, 8)
        )

        self.assertFalse(issue.is_returned())

    def test_overdue_issue(self):
        issue = Issue(
            1, 1, 1,
            date(2026, 12, 1),
            date(2026, 12, 8)
        )

        self.assertTrue(
            issue.is_overdue(date(2026, 12, 10))
        )

    def test_returned_issue(self):
        issue = Issue(
            1, 1, 1,
            date(2026, 12, 1),
            date(2026, 12, 8),
            date(2026, 12, 7)
        )

        self.assertTrue(issue.is_returned())
        self.assertFalse(issue.is_overdue(date(2026, 12, 10)))


if __name__ == "__main__":
    unittest.main()
