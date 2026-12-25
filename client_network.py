
import socket
import threading

from protocol import MessageBuffer, encode_message


class NetworkClient:
    """Manages TCP communication with the lab equipment server."""

    def __init__(self, host="192.168.100.39", port=5000, timeout=10):
        self.host = host
        self.port = port
        self.timeout = timeout

        self.socket = None
        self.message_buffer = MessageBuffer()
        self.lock = threading.RLock()

    def connect(self):
        """Connect to the server."""

        if self.socket is not None:
            return

        try:
            connection = socket.create_connection(
                (self.host, self.port),
                timeout=self.timeout
            )
            connection.settimeout(self.timeout)
            self.socket = connection

        except OSError as exc:
            raise ConnectionError(
                f"Could not connect to server: {exc}"
            ) from exc

    def disconnect(self):
        """Safely close the connection."""

        with self.lock:
            if self.socket is not None:
                try:
                    self.socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

                self.socket.close()
                self.socket = None
                self.message_buffer = MessageBuffer()

    def send_request(self, action, data=None, token=None):
        """Send a request and wait for its response."""

        if self.socket is None:
            raise ConnectionError("Not connected to server.")

        request = {
            "action": action,
            "data": data or {}
        }

        if token is not None:
            request["token"] = token

        with self.lock:
            try:
                self.socket.sendall(encode_message(request))

                while True:
                    received = self.socket.recv(4096)

                    if not received:
                        self.disconnect()
                        raise ConnectionError(
                            "Server closed the connection."
                        )

                    messages = self.message_buffer.receive(received)

                    if messages:
                        return messages[0]

            except (OSError, ValueError) as exc:
                self.disconnect()
                raise ConnectionError(
                    f"Communication failed: {exc}"
                ) from exc

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.disconnect()
