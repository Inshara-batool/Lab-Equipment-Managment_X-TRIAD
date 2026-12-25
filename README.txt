# X-TRIAD — Lab Equipment Issue and Return System

## 1. Project Overview

X-TRIAD is a centralized Lab Equipment Issue and Return System developed to manage laboratory equipment inventory, student equipment requests, equipment issuance, and returns.

The application follows a client-server architecture. Students and laboratory staff interact with the system through a graphical desktop application, while a central server processes requests and manages the SQLite database.

## 2. Technology Stack

- **Programming Language:** Python 3.12+
- **GUI:** Tkinter and ttk
- **Database:** SQLite
- **Communication:** TCP Sockets
- **Data Format:** JSON
- **Concurrency:** Python Threading
- **Password Security:** PBKDF2-HMAC-SHA256
- **Testing:** Python unittest
- **Packaging:** PyInstaller

## 3. System Architecture

The system consists of three main components:

1. **Client Application:** Provides the graphical interface for students and laboratory staff.
2. **TCP Server:** Handles client connections, authentication, requests, and business operations.
3. **SQLite Database:** Stores user accounts, equipment records, equipment requests, and issue/return transactions.

Clients communicate with the server using JSON messages over TCP. The server is responsible for all database operations.

## 4. User Roles

### Laboratory Administrator
- Secure login.
- View and search equipment.
- Add, update, and delete equipment.
- Review student equipment requests.
- Approve or reject requests.
- Issue equipment and process returns.
- View issue records and overdue equipment.

### Student
- Secure login.
- View and search available equipment.
- Submit equipment requests.
- View personal request status.
- View issued equipment and due dates.

## 5. Business Rules

- Only authenticated users can access protected operations.
- Only laboratory staff can perform administrative operations.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes.
- Equipment cannot be issued when available quantity is zero.
- A student may have a maximum of three active issues.
- The issue period is seven days.
- Students with overdue equipment cannot receive additional items.
- Equipment with issue history cannot be deleted.
- An issued item can only be returned once.
- Database transactions protect inventory consistency during concurrent requests.

## 6. Project Structure

```text
LabEquipmentSystem/
│
├── client_gui.py
├── client_network.py
├── server.py
├── protocol.py
├── security.py
├── models.py
├── database.py
├── service.py
├── schema.sql
│
├── data/
│   └── lab_equipment.db
│
├── tests/
│   ├── test_database.py
│   ├── test_models.py
│   ├── test_security.py
│   ├── test_issue_return.py
│   ├── test_service.py
│   ├── test_protocol.py
│   └── test_server.py
│
├── assets/
├── requirements.txt
├── pyproject.toml
├── uv.lock
├── .python-version
├── .gitignore
└── README.txt
```

## 7. Installation and Execution

### Requirements

- Python 3.12 or newer.
- Tkinter support.
- macOS, Linux, or Windows.

No third-party runtime packages are required.

### Environment Setup

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### Start the Server

Open a terminal in the project directory:

```bash
python server.py
```

The server listens on port 5000.

### Start the Client

Open a second terminal:

```bash
python client_gui.py
```

The graphical login window will appear.

For multiple computers, configure the client to connect to the server computer's LAN IP address and ensure port 5000 is accessible on the trusted local network.

## 8. Database

The application uses SQLite for persistent data storage.

The database is initialized using `schema.sql`. Foreign key constraints, indexes, transactions, and write-ahead logging support data integrity and concurrent access.

The database is managed exclusively by the server.

## 9. Testing

Run the complete automated test suite:

```bash
python -m unittest discover -s tests -v
```

The project has successfully passed 38 automated tests in the current verification run.

Testing covers authentication, role permissions, database operations, equipment issuance and returns, concurrent access, protocol handling, and server functionality.

## 10. Security

- Salted PBKDF2-HMAC-SHA256 password hashing.
- Server-side authentication and role authorization.
- Parameterized SQL queries.
- Session-based access control.
- Transactional database operations.
- Input validation and error handling.

## 11. Project Purpose

The purpose of X-TRIAD is to provide a reliable and centralized solution for laboratory equipment management, reducing manual record keeping and improving inventory tracking, accountability, and operational efficiency.