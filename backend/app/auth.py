"""鲸鱼智投 3.0 - 生产级微信鉴权 + HS256 JWT + 三级角色权限隔离（guest / member / admin）

特性：
1. 零额外三方加密依赖，纯标准库实现严格 HS256 JWT 签发与过期校验；
2. 当环境变量配置了 WX_APPID & WX_SECRET 时，自动向微信官方 jscode2session 换取真实 openid；
3. 未配置微信密钥的本地开发模式下，安全签发开发态 openid 并返回 auth_mode='dev_mode' 明确标识；
4. 严格隔离权限：
   - guest  : 游客，仅看脱敏演示与公开资讯
   - member : 普通会员，管自己自选股、模拟持仓、个人策略试算，禁止修改全局策略或发布官方观点
   - admin  : 管理员（通过 ADMIN_USER_IDS 配置，默认含 whale_admin），可改全局策略、发官方观点、生成兑换码、触发全局同步
"""

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, Optional

import httpx
from fastapi import Header, HTTPException

from app.database import get_user

JWT_SECRET = os.environ.get("CHAOGU_JWT_SECRET", "whale_zhitou_dev_secret_change_in_prod_2026")
JWT_EXPIRE_SECONDS = int(os.environ.get("CHAOGU_JWT_EXPIRE", str(7 * 86400)))
ADMIN_USER_IDS = {
    x.strip()
    for x in os.environ.get("ADMIN_USER_IDS", "whale_admin").split(",")
    if x.strip()
}


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * ((4 - len(s) % 4) % 4)
    return base64.urlsafe_b64decode(s + pad)


def create_access_token(user_id: str, role: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": now + JWT_EXPIRE_SECONDS,
    }
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            return None
        h_b64, p_b64, sig_b64 = parts
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        expected = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64url_decode(sig_b64)):
            return None
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def exchange_wx_code(wx_code: str, fallback_role: str = "member") -> Dict[str, Any]:
    """将小程序 wx.login() 获取的 code 换取真实微信 openid（未配置密钥时走安全开发态）"""
    appid = os.environ.get("WX_APPID", "").strip()
    secret = os.environ.get("WX_SECRET", "").strip()

    if appid and secret and wx_code:
        url = "https://api.weixin.qq.com/sns/jscode2session"
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(
                url,
                params={
                    "appid": appid,
                    "secret": secret,
                    "js_code": wx_code,
                    "grant_type": "authorization_code",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("openid"):
                uid = str(data["openid"])
                role = "admin" if uid in ADMIN_USER_IDS else "member"
                return {"user_id": uid, "role": role, "auth_mode": "wechat_official"}
            raise HTTPException(status_code=400, detail=f"微信登录校验失败：{data.get('errmsg', '未知错误')}")

    # 开发模式（本地联调/体验）
    if fallback_role == "admin":
        return {"user_id": "whale_admin", "role": "admin", "auth_mode": "dev_mode"}
    clean_code = hashlib.sha256((wx_code or "member_demo").encode("utf-8")).hexdigest()[:12]
    uid = f"wx_{clean_code}"
    role = "admin" if uid in ADMIN_USER_IDS else "member"
    return {"user_id": uid, "role": role, "auth_mode": "dev_mode"}


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return authorization.strip()


def get_optional_user(authorization: Optional[str] = Header(default=None)) -> Optional[Dict[str, Any]]:
    token = _extract_bearer(authorization)
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    user = get_user(payload["sub"])
    if not user:
        return None
    if user["user_id"] in ADMIN_USER_IDS:
        user["role"] = "admin"
    return user


def require_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    user = get_optional_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="请先登录后再执行此操作")
    return user


def require_admin(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    user = require_user(authorization)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="权限不足：仅管理员可执行此操作")
    return user
