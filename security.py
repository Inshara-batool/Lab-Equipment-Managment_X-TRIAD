
import hashlib
import hmac
import secrets


# Required assignment configuration
ALGORITHM = "sha256"
ITERATIONS = 200_000
SALT_SIZE = 16


def make_hash(password: str) -> str:
    """Generate a salted PBKDF2 password hash."""

    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty.")

    salt = secrets.token_bytes(SALT_SIZE)

    key = hashlib.pbkdf2_hmac(
        ALGORITHM,
        password.encode("utf-8"),
        salt,
        ITERATIONS
    )

    return f"{salt.hex()}:{key.hex()}"


def check_password(password: str, stored_hash: str) -> bool:
    """Verify a password against its stored hash."""

    if not isinstance(password, str):
        return False

    try:
        salt_hex, key_hex = stored_hash.split(":")

        salt = bytes.fromhex(salt_hex)
        expected_key = bytes.fromhex(key_hex)

        if len(salt) != SALT_SIZE:
            return False

        if len(expected_key) != hashlib.sha256().digest_size:
            return False

        actual_key = hashlib.pbkdf2_hmac(
            ALGORITHM,
            password.encode("utf-8"),
            salt,
            ITERATIONS
        )

        return hmac.compare_digest(
            actual_key,
            expected_key
        )

    except (ValueError, TypeError, AttributeError):
        return False
