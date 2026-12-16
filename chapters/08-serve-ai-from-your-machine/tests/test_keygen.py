import re
import stat
from pathlib import Path

from server import keygen

ROOT = Path(__file__).parent.parent


def test_key_shape():
    key = keygen.new_key()
    assert re.fullmatch(r"hush-[A-Za-z0-9]{32}", key)


def test_keys_differ():
    assert len({keygen.new_key() for _ in range(100)}) == 100


def test_save_key_writes_env_and_hides_it(tmp_path):
    env = tmp_path / ".env"
    message = keygen.save_key(env)
    text = env.read_text()
    assert re.fullmatch(r"HUSH_API_KEY=hush-[A-Za-z0-9]{32}\n", text)
    assert text.split("=")[1].strip() not in message
    assert stat.S_IMODE(env.stat().st_mode) == 0o600


def test_save_key_keeps_an_existing_key(tmp_path):
    env = tmp_path / ".env"
    env.write_text("HUSH_API_KEY=keep-me\n")
    assert "keeping" in keygen.save_key(env)
    assert env.read_text() == "HUSH_API_KEY=keep-me\n"


def test_example_env_has_no_real_key():
    text = (ROOT / ".env.example").read_text()
    assert not re.search(r"hush-[A-Za-z0-9]{16,}", text)
