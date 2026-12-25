"""用户中心、微信登录/演示登录、策略解锁权益、自选股、建议反馈接口"""

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.database import create_feedback, get_user, get_watchlist, toggle_watchlist, upsert_user

router = APIRouter(prefix="/api/user", tags=["user"])


class LoginRequest(BaseModel):
    wx_code: str = ""
    nickname: str = "鲸鱼投资客"
    phone: str = ""


class WatchlistToggleRequest(BaseModel):
    user_id: str = "whale_admin"
    code: str
    name: str


class FeedbackRequest(BaseModel):
    user_id: str = "whale_admin"
    content: str
    contact: str = ""


@router.post("/login")
def login(req: LoginRequest):
    """支持微信小程序 wx.login 凭证接入（开发模式自动签发演示 user_id 并解锁全部量化池）"""
    uid = f"wx_{req.wx_code[:12]}" if req.wx_code else "whale_admin"
    user = upsert_user(uid, req.nickname or "鲸鱼投资客", req.phone, unlocked=1)
    return {"ok": True, "user": user}


@router.get("/profile")
def profile(user_id: str = Query("whale_admin")):
    user = get_user(user_id)
    if not user:
        user = upsert_user(user_id, "鲸鱼体验官", "", unlocked=1)
    watchlist = get_watchlist(user_id)
    return {"user": user, "watchlist_count": len(watchlist), "watchlist": watchlist}


@router.post("/watchlist/toggle")
def watchlist_toggle(req: WatchlistToggleRequest):
    res = toggle_watchlist(req.user_id, req.code, req.name)
    return {"ok": True, **res}


@router.get("/watchlist")
def watchlist_list(user_id: str = Query("whale_admin")):
    return {"items": get_watchlist(user_id)}


@router.post("/feedback")
def submit_feedback(req: FeedbackRequest):
    fid = create_feedback(req.user_id, req.content, req.contact)
    return {"ok": True, "feedback_id": fid, "message": "感谢您的宝贵建议，我们已收到！"}
