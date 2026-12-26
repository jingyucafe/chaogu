"""鲸鱼智投 3.0 - 模拟持仓与止盈止损预警路由

功能：
1. POST /api/portfolio/buy     -> 一键记入模拟持仓（自动绑定 CYQ 压力位止盈线 + 建议止损线）
2. POST /api/portfolio/{id}/close -> 按现价平仓结算，自动记入实盘/模拟盘胜率与收益账本
3. GET  /api/portfolio         -> 返回全部持仓实时浮盈浮亏，并自动输出止损/止盈触发预警！
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import get_optional_user, require_user
from app.data.provider import get_live_spot_and_sectors, get_stock_by_code
from app.database import close_paper_position, create_paper_position, list_paper_positions

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class BuyPositionRequest(BaseModel):
    code: str
    name: str
    sector: str = ""
    entry_price: float
    shares: int = 1000
    stop_loss: float
    target_pressure: float
    note: str = ""


class ClosePositionRequest(BaseModel):
    exit_price: Optional[float] = None


def _compute_alert(cur_price: float, stop_loss: float, target_pressure: float, status: str) -> Dict[str, str]:
    if status == "closed":
        return {"level": "closed", "label": "已平仓结算", "color": "#64748B"}
    if cur_price <= stop_loss:
        return {"level": "stop_loss", "label": "🚨 触及止损线·建议果断止损", "color": "#DC2626"}
    if cur_price >= target_pressure:
        return {"level": "take_profit", "label": "🎯 到达CYQ压力区·建议分批止盈", "color": "#059669"}
    if cur_price <= stop_loss * 1.015:
        return {"level": "near_stop", "label": "⚠ 逼近止损位·密切盯盘", "color": "#D97706"}
    return {"level": "safe", "label": "📈 持仓安全运行中", "color": "#2563EB"}


@router.get("")
def get_portfolio(user: Optional[Dict[str, Any]] = Depends(get_optional_user)):
    uid = user["user_id"] if user else "whale_admin"
    rows = list_paper_positions(uid)
    spot_map = {s["code"]: s for s in get_live_spot_and_sectors()["stocks"]}

    open_list: List[Dict[str, Any]] = []
    closed_list: List[Dict[str, Any]] = []
    total_cost = 0.0
    total_pnl = 0.0
    alerts_count = 0

    for r in rows:
        live = spot_map.get(r["code"])
        cur_price = float(live["price"]) if live else float(r["entry_price"])
        ref_price = float(r["exit_price"]) if r["status"] == "closed" and r["exit_price"] > 0 else cur_price
        pnl_pct = round((ref_price - r["entry_price"]) / max(r["entry_price"], 0.01) * 100, 2)
        pnl_amt = round((ref_price - r["entry_price"]) * r["shares"], 2)
        alert = _compute_alert(cur_price, r["stop_loss"], r["target_pressure"], r["status"])
        if alert["level"] in ("stop_loss", "take_profit", "near_stop"):
            alerts_count += 1

        enriched = {
            **r,
            "current_price": round(cur_price, 2),
            "pnl_pct": pnl_pct,
            "pnl_amount": pnl_amt,
            "alert": alert,
        }
        total_cost += r["entry_price"] * r["shares"]
        total_pnl += pnl_amt
        if r["status"] == "open":
            open_list.append(enriched)
        else:
            closed_list.append(enriched)

    win_closed = sum(1 for x in closed_list if x["pnl_pct"] > 0)
    win_rate = round(win_closed / len(closed_list) * 100, 1) if closed_list else 0.0

    return {
        "summary": {
            "open_count": len(open_list),
            "closed_count": len(closed_list),
            "alerts_count": alerts_count,
            "total_pnl_amount": round(total_pnl, 2),
            "total_pnl_pct": round(total_pnl / max(total_cost, 1.0) * 100, 2),
            "closed_win_rate": win_rate,
        },
        "open_positions": open_list,
        "closed_positions": closed_list[:20],
    }


@router.post("/buy")
def buy_paper_position(req: BuyPositionRequest, user: Dict[str, Any] = Depends(require_user)):
    pos = create_paper_position(
        user_id=user["user_id"],
        code=req.code,
        name=req.name,
        sector=req.sector,
        entry_price=req.entry_price,
        shares=req.shares,
        stop_loss=req.stop_loss,
        target_pressure=req.target_pressure,
        note=req.note,
    )
    return {"ok": True, "position": pos, "message": f"已记入模拟持仓：{req.name}（止损¥{req.stop_loss} / 止盈¥{req.target_pressure}）"}


@router.post("/{position_id}/close")
def close_position(
    position_id: int,
    req: ClosePositionRequest,
    user: Dict[str, Any] = Depends(require_user),
):
    rows = list_paper_positions(user["user_id"])
    target = next((r for r in rows if r["id"] == position_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="未找到该持仓记录")

    exit_p = req.exit_price
    if exit_p is None:
        st = get_stock_by_code(target["code"])
        exit_p = float(st["price"]) if st else float(target["entry_price"])

    closed = close_paper_position(user["user_id"], position_id, round(exit_p, 2))
    return {"ok": True, "position": closed}
