import os
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jose import JWTError, jwt

ALGORITHM = "HS256"
SECRET_KEY = os.getenv("JWT_SECRET", "")
TOKEN_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
_hasher = PasswordHasher()

def hash_password(password: str) -> str:
    return _hasher.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except VerifyMismatchError:
        return False

def create_access_token(user_id: int, role: str, password_version: int = 0) -> str:
    if len(SECRET_KEY) < 32:
        raise RuntimeError("JWT_SECRET must be configured with at least 32 characters")
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({
        "sub": str(user_id),
        "role": role,
        "ver": password_version,
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": expires,
    }, SECRET_KEY, algorithm=ALGORITHM)

def decode_access_token(token: str):
    if len(SECRET_KEY) < 32:
        raise RuntimeError("JWT_SECRET must be configured with at least 32 characters")
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
