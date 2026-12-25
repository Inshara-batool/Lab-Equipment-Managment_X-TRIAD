
import json


MAX_MESSAGE_SIZE = 1_000_000


def encode_message(data):
    """Convert a Python dictionary into a newline-terminated JSON message."""

    if not isinstance(data, dict):
        raise ValueError("Message must be a dictionary.")

    try:
        message = json.dumps(data, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("Message contains invalid JSON data.") from exc

    encoded = (message + "\n").encode("utf-8")

    if len(encoded) > MAX_MESSAGE_SIZE:
        raise ValueError("Message exceeds maximum allowed size.")

    return encoded


def decode_message(data):
    """Decode one complete newline-terminated JSON message."""

    if not isinstance(data, bytes):
        raise ValueError("Message must be bytes.")

    if len(data) > MAX_MESSAGE_SIZE:
        raise ValueError("Message exceeds maximum allowed size.")

    try:
        message = data.decode("utf-8").strip()

        if not message:
            raise ValueError("Empty message.")

        result = json.loads(message)

        if not isinstance(result, dict):
            raise ValueError("Message must contain a JSON object.")

        return result

    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid JSON message.") from exc


class MessageBuffer:
    """Collect TCP data until complete newline-delimited messages arrive."""

    def __init__(self):
        self.buffer = bytearray()

    def receive(self, data):
        if not isinstance(data, bytes):
            raise ValueError("Received data must be bytes.")

        self.buffer.extend(data)

        if len(self.buffer) > MAX_MESSAGE_SIZE and b"\n" not in self.buffer:
            self.buffer.clear()
            raise ValueError("Message exceeds maximum allowed size.")

        messages = []

        while b"\n" in self.buffer:
            line, _, remaining = self.buffer.partition(b"\n")
            self.buffer = bytearray(remaining)

            if len(line) > MAX_MESSAGE_SIZE:
                raise ValueError("Message exceeds maximum allowed size.")

            if line.strip():
                messages.append(decode_message(bytes(line)))

        if len(self.buffer) > MAX_MESSAGE_SIZE:
            self.buffer.clear()
            raise ValueError("Message exceeds maximum allowed size.")

        return messages
