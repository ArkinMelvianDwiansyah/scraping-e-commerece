"""Cryptographic password hashing & session token helpers using Python stdlib."""
import hashlib
import hmac
import secrets

PBKDF2_ITERATIONS = 120_000


def hash_password(plain_password: str) -> str:
    """Create salted PBKDF2-HMAC-SHA256 hash stored as 'pbkdf2_sha256$<iters>$<salt>$<digest>'."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify plaintext password against stored PBKDF2-SHA256 hash cleanly."""
    if not plain_password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt = parts[2]
        expected_hex = parts[3]
    except ValueError:
        return False

    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    return hmac.compare_digest(dk.hex(), expected_hex)


def generate_session_token() -> str:
    """Generate a high-entropy random session token for HTTPOnly cookies."""
    return secrets.token_urlsafe(32)


def hash_session_token(raw_token: str) -> str:
    """Hash session token using SHA-256 before storing or querying in database."""
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()
