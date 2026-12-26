"""用户中心、生产级微信登录 + JWT 签发、三级角色隔离、VIP 兑换码解锁、自选股与建议反馈"""

import secrets
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.auth import (
    create_access_token,
    exchange_wx_code,
    get_optional_user,
    require_admin,
    require_user,
)
from app.database import (
    create_feedback,
    create_redeem_code,
    get_user,
    get_watchlist,
    redeem_unlock_code,
    toggle_watchlist,
    upsert_user,
)

router = APIRouter(prefix="/api/user", tags=["user"])


class LoginRequest(BaseModel):
    wx_code: str = ""
    nickname: str = "鲸鱼投资客"
    phone: str = ""
    login_as: str = "member"  # 仅未配置微信密钥的开发态支持 'admin' / 'member' 切换测试


class RedeemRequest(BaseModel):
    code: str


class CreateCodeRequest(BaseModel):
    code: Optional[str] = None
    max_uses: int = 10
    note: str = "VIP 会员解锁码"


class WatchlistToggleRequest(BaseModel):
    code: str
    name: str


class FeedbackRequest(BaseModel):
    content: str
    contact: str = ""


@router.post("/login")
def login(req: LoginRequest):
    """微信小程序 wx.login() 登录 -> 换取真实 openid（或开发态 openid）并签发 HS256 JWT"""
    wx_info = exchange_wx_code(req.wx_code, fallback_role=req.login_as)
    uid = wx_info["user_id"]
    role = wx_info["role"]
    # 管理员默认解锁；普通会员默认先锁定（需兑换码或管理员授权解锁，方便商业化/社区运营）
    unlocked = 1 if role == "admin" else 0
    user = upsert_user(uid, req.nickname or "鲸鱼投资客", req.phone, unlocked=unlocked, role=role)
    token = create_access_token(user["user_id"], user["role"])
    return {
        "ok": True,
        "auth_mode": wx_info["auth_mode"],
        "token": token,
        "user": user,
    }


@router.get("/profile")
def profile(user: Optional[Dict[str, Any]] = Depends(get_optional_user)):
    if not user:
        return {"authenticated": False, "user": None, "watchlist_count": 0, "watchlist": []}
    watchlist = get_watchlist(user["user_id"])
    return {
        "authenticated": True,
        "user": user,
        "watchlist_count": len(watchlist),
        "watchlist": watchlist,
    }


@router.post("/redeem")
def redeem_code(req: RedeemRequest, user: Dict[str, Any] = Depends(require_user)):
    """普通会员输入 VIP 兑换码解锁全部量化选股池"""
    res = redeem_unlock_code(user["user_id"], req.code)
    if not res["ok"]:
        raise HTTPException(status_code=400, detail=res["message"])
    return res


@router.post("/admin/codes")
def admin_generate_code(req: CreateCodeRequest, admin: Dict[str, Any] = Depends(require_admin)):
    """仅管理员：生成新的 VIP 会员兑换码"""
    code_str = (req.code or f"JY{secrets.token_hex(3).upper()}").strip().upper()
    row = create_redeem_code(code_str, max_uses=req.max_uses, note=req.note, created_by=admin["user_id"])
    return {"ok": True, "redeem_code": row}


@router.post("/watchlist/toggle")
def watchlist_toggle(req: WatchlistToggleRequest, user: Dict[str, Any] = Depends(require_user)):
    res = toggle_watchlist(user["user_id"], req.code, req.name)
    return {"ok": True, **res}


@router.get("/watchlist")
def watchlist_list(user: Dict[str, Any] = Depends(require_user)):
    return {"items": get_watchlist(user["user_id"])}


@router.post("/feedback")
def submit_feedback(req: FeedbackRequest, user: Optional[Dict[str, Any]] = Depends(get_optional_user)):
    uid = user["user_id"] if user else "guest"
    fid = create_feedback(uid, req.content, req.contact)
    return {"ok": True, "feedback_id": fid, "message": "感谢您的宝贵建议，我们已收到！"}
