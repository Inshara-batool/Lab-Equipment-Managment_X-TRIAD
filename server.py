
import socketserver
import argparse

from database import Database
from protocol import MessageBuffer, encode_message
from service import LabEquipmentService


# ==========================================
# SERVER CONFIGURATION
# ==========================================

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 5000
BUFFER_SIZE = 4096


# ==========================================
# REQUEST HANDLER
# ==========================================

class ClientHandler(socketserver.BaseRequestHandler):
    """Handle requests from one connected client."""

    def handle(self):
        service = self.server.service
        message_buffer = MessageBuffer()

        print(f"Client connected: {self.client_address}")

        try:
            while True:
                received = self.request.recv(BUFFER_SIZE)

                if not received:
                    break

                try:
                    messages = message_buffer.receive(received)

                    for request in messages:
                        response = self.process_request(
                            service, request
                        )

                        self.request.sendall(
                            encode_message(response)
                        )

                except ValueError as exc:
                    self.request.sendall(
                        encode_message({
                            "success": False,
                            "error": str(exc)
                        })
                    )
                    break

        except (ConnectionError, OSError) as exc:
            print(f"Client connection ended: {exc}")

        finally:
            print(f"Client disconnected: {self.client_address}")

    def process_request(self, service, request):
        """Validate and dispatch a client request."""

        try:
            if not isinstance(request, dict):
                raise ValueError("Invalid request format.")

            action = request.get("action")
            data = request.get("data", {})
            token = request.get("token")

            if not isinstance(action, str):
                raise ValueError("Invalid action.")

            if not isinstance(data, dict):
                raise ValueError("Request data must be an object.")

            # ======================================
            # AUTHENTICATION
            # ======================================

            if action == "LOGIN":
                result = service.login(
                    data.get("reg_no", ""),
                    data.get("password", "")
                )

            elif action == "LOGOUT":
                result = service.logout(token)

            # ======================================
            # EQUIPMENT OPERATIONS
            # ======================================

            elif action == "LIST_EQUIPMENT":
                result = service.list_equipment(token)

            elif action == "SEARCH_EQUIPMENT":
                result = service.search_equipment(
                    token,
                    data.get("search_text", "")
                )

            elif action == "ADD_EQUIPMENT":
                result = service.add_equipment(
                    token,
                    data.get("name"),
                    data.get("category"),
                    data.get("total_qty")
                )

            elif action == "UPDATE_EQUIPMENT":
                result = service.update_equipment(
                    token,
                    data.get("equipment_id"),
                    data.get("name"),
                    data.get("category"),
                    data.get("total_qty")
                )

            elif action == "DELETE_EQUIPMENT":
                result = service.delete_equipment(
                    token,
                    data.get("equipment_id")
                )

            # ======================================
            # STUDENT EQUIPMENT REQUESTS
            # ======================================

            elif action == "REQUEST_EQUIPMENT":
                result = service.request_equipment(
                    token,
                    data.get("equipment_id")
                )

            elif action == "MY_REQUESTS":
                result = service.my_requests(token)

            # ======================================
            # STAFF REQUEST MANAGEMENT
            # ======================================

            elif action == "LIST_REQUESTS":
                result = service.list_requests(
                    token,
                    data.get("status", "pending")
                )

            elif action == "REVIEW_REQUEST":
                result = service.review_request(
                    token,
                    data.get("request_id"),
                    data.get("decision"),
                    data.get("decision_note", "")
                )

            # ======================================
            # ISSUE AND RETURN OPERATIONS
            # ======================================

            elif action == "MY_ISSUES":
                result = service.my_issues(token)

            elif action == "ISSUE_ITEM":
                result = service.issue_item(
                    token,
                    data.get("student_id"),
                    data.get("equipment_id")
                )

            elif action == "RETURN_ITEM":
                result = service.return_item(
                    token,
                    data.get("issue_id")
                )

            elif action == "LIST_ISSUES":
                result = service.list_issues(
                    token,
                    data.get("overdue_only", False)
                )

            else:
                raise ValueError("Unknown action.")

            return {
                "success": True,
                "data": result
            }

        except (ValueError, PermissionError) as exc:
            return {
                "success": False,
                "error": str(exc)
            }

        except Exception:
            return {
                "success": False,
                "error": "An internal server error occurred."
            }


# ==========================================
# MULTITHREADED TCP SERVER
# ==========================================

class LabEquipmentTCPServer(socketserver.ThreadingTCPServer):

    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address, service):
        self.service = service

        super().__init__(
            server_address,
            ClientHandler
        )


# ==========================================
# START SERVER
# ==========================================

def main():
    parser = argparse.ArgumentParser(
        description="Lab Equipment Issue and Return System Server"
    )

    parser.add_argument(
        "--host",
        default=DEFAULT_HOST
    )

    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT
    )

    args = parser.parse_args()

    database = Database()
    database.initialize()

    service = LabEquipmentService(database)

    try:
        with LabEquipmentTCPServer(
            (args.host, args.port),
            service
        ) as server:

            print("=" * 50)
            print("LAB EQUIPMENT SYSTEM SERVER")
            print("=" * 50)
            print(f"Listening on {args.host}:{args.port}")
            print("Waiting for client connections...")
            print("Press CTRL+C to stop the server.")

            server.serve_forever()

    except KeyboardInterrupt:
        print("\nServer shutting down.")

    except OSError as exc:
        print(f"Server startup failed: {exc}")


if __name__ == "__main__":
    main()
