
import tempfile
import unittest
from pathlib import Path

from database import Database


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        db_path = Path(self.temp_dir.name) / "test.db"

        self.db = Database(db_path)
        self.db.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_database_initialization(self):
        with self.db.connection() as conn:
            tables = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            ).fetchall()

        table_names = {row["name"] for row in tables}

        self.assertTrue(
            {"users", "equipment", "issues"}.issubset(table_names)
        )

    def test_add_and_retrieve_equipment(self):
        equipment_id = self.db.add_equipment(
            "Arduino Uno",
            "Microcontroller",
            5
        )

        equipment = self.db.get_equipment(equipment_id)

        self.assertEqual(equipment["name"], "Arduino Uno")
        self.assertEqual(equipment["total_qty"], 5)
        self.assertEqual(equipment["available_qty"], 5)

    def test_search_equipment(self):
        self.db.add_equipment(
            "Arduino Uno",
            "Microcontroller",
            5
        )

        results = self.db.search_equipment("Arduino")

        self.assertEqual(len(results), 1)

    def test_duplicate_registration_number(self):
        self.db.create_user(
            "FA20-BSE-001",
            "Test Student",
            "student",
            "test_hash"
        )

        with self.assertRaises(Exception):
            self.db.create_user(
                "FA20-BSE-001",
                "Another Student",
                "student",
                "another_hash"
            )


if __name__ == "__main__":
    unittest.main()
