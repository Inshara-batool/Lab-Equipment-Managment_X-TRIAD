
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from database import Database


class TestIssueReturn(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test.db"

        self.db = Database(db_path)
        self.db.initialize()

        self.user_id = self.db.create_user(
            "BSE-001",
            "Test Student",
            "student",
            "test_hash"
        )

        self.equipment_id = self.db.add_equipment(
            "Arduino Uno",
            "Microcontroller",
            1
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_issue_reduces_available_quantity(self):
        self.db.issue_item(
            self.user_id,
            self.equipment_id,
            "2026-12-21",
            "2026-12-28"
        )

        equipment = self.db.get_equipment(self.equipment_id)

        self.assertEqual(equipment["available_qty"], 0)

    def test_return_restores_available_quantity(self):
        issue_id = self.db.issue_item(
            self.user_id,
            self.equipment_id,
            "2026-12-21",
            "2026-12-28"
        )

        self.db.return_item(issue_id, "2026-12-23")

        equipment = self.db.get_equipment(self.equipment_id)
        issue = self.db.get_issue(issue_id)

        self.assertEqual(equipment["available_qty"], 1)
        self.assertEqual(issue["return_date"], "2026-12-23")

    def test_duplicate_return_is_rejected(self):
        issue_id = self.db.issue_item(
            self.user_id,
            self.equipment_id,
            "2026-12-21",
            "2026-12-28"
        )

        self.db.return_item(issue_id, "2026-12-23")

        with self.assertRaises(ValueError):
            self.db.return_item(issue_id, "2026-12-24")

        equipment = self.db.get_equipment(self.equipment_id)
        self.assertEqual(equipment["available_qty"], 1)

    def test_unavailable_equipment_cannot_be_issued(self):
        self.db.issue_item(
            self.user_id,
            self.equipment_id,
            "2026-12-21",
            "2026-12-28"
        )

        with self.assertRaises(ValueError):
            self.db.issue_item(
                self.user_id,
                self.equipment_id,
                "2026-12-21",
                "2026-12-28"
            )

        equipment = self.db.get_equipment(self.equipment_id)
        self.assertEqual(equipment["available_qty"], 0)

    def test_two_clients_compete_for_last_item(self):
        def attempt_issue():
            try:
                self.db.issue_item(
                    self.user_id,
                    self.equipment_id,
                    "2026-12-21",
                    "2026-12-28"
                )
                return "success"
            except ValueError:
                return "unavailable"

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(
                lambda _: attempt_issue(),
                range(2)
            ))

        self.assertEqual(results.count("success"), 1)
        self.assertEqual(results.count("unavailable"), 1)

        equipment = self.db.get_equipment(self.equipment_id)
        self.assertEqual(equipment["available_qty"], 0)


if __name__ == "__main__":
    unittest.main()
