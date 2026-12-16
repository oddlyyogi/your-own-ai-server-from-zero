"""Hush: make a random API key and save it in .env (never printed)."""
import secrets
import string
from pathlib import Path

ENV_FILE = Path(__file__).parent.parent / ".env"
LETTERS = string.ascii_letters + string.digits


def new_key(length=32):
    chars = [secrets.choice(LETTERS) for _ in range(length)]
    return "hush-" + "".join(chars)


def save_key(path=ENV_FILE):
    path = Path(path)
    if path.exists():
        return f"{path.name} already exists: keeping its key"
    path.write_text(f"HUSH_API_KEY={new_key()}\n")
    path.chmod(0o600)  # only our user can read it
    return f"wrote a new key to {path.name}"


if __name__ == "__main__":
    print(save_key())
