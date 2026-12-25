
import unittest

from security import make_hash, check_password


class TestSecurity(unittest.TestCase):

    def test_password_hash_generation(self):
        password = "MySecurePassword123!"

        hashed = make_hash(password)

        self.assertNotEqual(password, hashed)
        self.assertIn(":", hashed)

    def test_correct_password(self):
        password = "MySecurePassword123!"

        hashed = make_hash(password)

        self.assertTrue(
            check_password(password, hashed)
        )

    def test_incorrect_password(self):
        hashed = make_hash("CorrectPassword123!")

        self.assertFalse(
            check_password("WrongPassword123!", hashed)
        )

    def test_unique_salts(self):
        password = "SamePassword123!"

        hash_one = make_hash(password)
        hash_two = make_hash(password)

        self.assertNotEqual(hash_one, hash_two)

    def test_empty_password(self):
        with self.assertRaises(ValueError):
            make_hash("")

    def test_invalid_hash(self):
        self.assertFalse(
            check_password("password", "invalid_hash")
        )


if __name__ == "__main__":
    unittest.main()
