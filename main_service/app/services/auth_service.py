"""用户认证服务：密码哈希 + JWT 签发/校验。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from config.settings import Settings
from db import get_db
from models import UserModel

# argon2 密码哈希
password_hash = PasswordHash.recommended()

# OAuth2 token 提取（从 Authorization: Bearer <token>）
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")


def get_password_hash(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return password_hash.verify(plain, hashed)


def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=Settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, Settings.JWT_SECRET_KEY, algorithm=Settings.JWT_ALGORITHM)


def decode_token(token: str) -> str:
    """解码 JWT，返回 username；非法则抛 401。"""
    try:
        payload = jwt.decode(
            token, Settings.JWT_SECRET_KEY, algorithms=[Settings.JWT_ALGORITHM]
        )
        return payload["sub"]
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效或过期的凭证",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> UserModel:
    """FastAPI 依赖：校验 token，返回当前用户。"""
    username = decode_token(token)
    user = db.query(UserModel).filter(UserModel.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")
    if user.disabled:
        raise HTTPException(status_code=400, detail="用户已被禁用")
    return user