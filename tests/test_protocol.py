
import unittest

from protocol import encode_message, decode_message, MessageBuffer


class TestProtocol(unittest.TestCase):

    def test_encode_message(self):
        result = encode_message({"action": "LOGIN"})
        self.assertTrue(result.endswith(b"\n"))

    def test_decode_message(self):
        result = decode_message(b'{"action": "LOGIN"}\n')
        self.assertEqual(result["action"], "LOGIN")

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            decode_message(b"invalid json\n")

    def test_non_dictionary_message(self):
        with self.assertRaises(ValueError):
            decode_message(b'["LOGIN"]\n')

    def test_multiple_messages(self):
        buffer = MessageBuffer()

        result = buffer.receive(
            b'{"action":"LOGIN"}\n{"action":"LOGOUT"}\n'
        )

        self.assertEqual(len(result), 2)

    def test_partial_message(self):
        buffer = MessageBuffer()

        first = buffer.receive(b'{"action":')
        second = buffer.receive(b'"LOGIN"}\n')

        self.assertEqual(first, [])
        self.assertEqual(second[0]["action"], "LOGIN")

    def test_invalid_message_type(self):
        with self.assertRaises(ValueError):
            encode_message("LOGIN")


if __name__ == "__main__":
    unittest.main()
