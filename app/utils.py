import secrets
import string

BASE62 = string.ascii_letters + string.digits
RESERVED = {"docs", "redoc", "urls", "shorten", "stats"}


def generate_code() -> str:
    return "".join(secrets.choice(BASE62) for _ in range(6))
