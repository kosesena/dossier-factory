"""scrypt password hashing, run off the event loop on a small bounded pool.

Each hash needs about 16 MiB and tens of milliseconds of CPU, so the pool size
bounds memory while 50 concurrent logins still finish well inside 5 s.
"""

import asyncio
import hashlib
import hmac
import re
import secrets
from concurrent.futures import ThreadPoolExecutor

_N, _R, _P = 2**14, 8, 1
_PREFIX = f"scrypt${_N}${_R}${_P}$"
_STORED = re.compile(re.escape(_PREFIX) + r"[0-9a-f]{32}\$[0-9a-f]{64}")
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="scrypt")


def _derive(password: str, salt: bytes) -> bytes:
    # surrogatepass: a login attempt with unencodable text must fail, not crash.
    return hashlib.scrypt(password.encode("utf-8", "surrogatepass"), salt=salt,
                          n=_N, r=_R, p=_P, dklen=32)


def _hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{_PREFIX}{salt.hex()}${_derive(password, salt).hex()}"


def _verify(password: str, stored: str) -> bool:
    salt, digest = stored.removeprefix(_PREFIX).split("$")
    return hmac.compare_digest(_derive(password, bytes.fromhex(salt)), bytes.fromhex(digest))


def is_password_hash(value: object) -> bool:
    return isinstance(value, str) and _STORED.fullmatch(value) is not None


async def hash_password(password: str) -> str:
    return await asyncio.get_running_loop().run_in_executor(_POOL, _hash, password)


async def verify_password(password: str, stored: str) -> bool:
    return await asyncio.get_running_loop().run_in_executor(_POOL, _verify, password, stored)


# Verified against when an email is unknown, so both failures cost the same.
DECOY_HASH = _hash(secrets.token_hex(16))
