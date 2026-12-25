
import tempfile
import unittest
from pathlib import Path

from database import Database
from service import LabEquipmentService


class TestLabEquipmentService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        test_db_path = Path(self.temp_dir.name) / "test.db"

        self.db = Database(test_db_path)
        self.db.initialize()

        self.service = LabEquipmentService(self.db)

        self.student_id = self.service.register_user(
            "STU001",
            "Test Student",
            "student",
            "Student@12345"
        )

        self.staff_id = self.service.register_user(
            "STAFF001",
            "Test Staff",
            "staff",
            "Staff@12345"
        )

        self.student_token = self.service.login(
            "STU001", "Student@12345"
        )["token"]

        self.staff_token = self.service.login(
            "STAFF001", "Staff@12345"
        )["token"]

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_student_login(self):
        self.assertIn(self.student_token, self.service.sessions)

    def test_staff_login(self):
        self.assertIn(self.staff_token, self.service.sessions)

    def test_student_cannot_add_equipment(self):
        with self.assertRaises(PermissionError):
            self.service.add_equipment(
                self.student_token, "Laptop", "Computer", 5
            )

    def test_student_cannot_update_equipment(self):
        with self.assertRaises(PermissionError):
            self.service.update_equipment(
                self.student_token, 1, "Laptop", "Computer", 5
            )

    def test_student_cannot_delete_equipment(self):
        with self.assertRaises(PermissionError):
            self.service.delete_equipment(self.student_token, 1)

    def test_unauthenticated_access_blocked(self):
        with self.assertRaises(PermissionError):
            self.service.list_equipment("invalid-token")

    def test_staff_can_add_equipment(self):
        result = self.service.add_equipment(
            self.staff_token, "Test Laptop", "Computer", 5
        )
        self.assertIsNotNone(result)


if __name__ == "__main__":
    unittest.main()
