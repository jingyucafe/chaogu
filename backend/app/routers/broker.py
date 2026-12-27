"""鲸鱼智投 - 外部实盘券商持仓桥接与 CSV 同步路由

接口：
1. GET  /api/broker/positions -> 查看合并后的实盘券商持仓 + 模拟盘持仓及 CYQ 止盈止损预警
2. POST /api/broker/sync      -> 接收本地 QMT/miniQMT/PTrade 桥接脚本推送的真实持仓（需 JWT 登录）
3. POST /api/broker/sync/csv  -> 一键解析导入同花顺/东方财富/华泰/通达信导出的持仓 CSV 文本（需 JWT 登录）
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import get_optional_user, require_user
from app.services.broker_sync import (
    get_enriched_positions_summary,
    parse_broker_csv,
    sync_external_positions,
)

router = APIRouter(prefix="/api/broker", tags=["broker"])


class BrokerPositionItem(BaseModel):
    code: str
    name: str = ""
    shares: int
    available_shares: Optional[int] = None
    cost_price: float
    stop_loss: Optional[float] = None
    target_pressure: Optional[float] = None


class BrokerSyncRequest(BaseModel):
    account_source: str = "qmt_live"  # qmt_live | ptrade_bridge | broker_csv
    account_label: str = "我的实盘QMT"
    replace_existing: bool = True
    positions: List[BrokerPositionItem]


class BrokerCsvSyncRequest(BaseModel):
    account_label: str = "券商CSV导入"
    replace_existing: bool = True
    csv_text: str


@router.get("/positions")
def get_broker_positions(user: Optional[Dict[str, Any]] = Depends(get_optional_user)):
    uid = user["user_id"] if user else "whale_admin"
    return get_enriched_positions_summary(uid)


@router.post("/sync")
def sync_broker_positions(req: BrokerSyncRequest, user: Dict[str, Any] = Depends(require_user)):
    return sync_external_positions(
        user_id=user["user_id"],
        account_source=req.account_source,
        account_label=req.account_label,
        positions=[p.model_dump() for p in req.positions],
        replace_existing=req.replace_existing,
    )


@router.post("/sync/csv")
def sync_broker_csv(req: BrokerCsvSyncRequest, user: Dict[str, Any] = Depends(require_user)):
    parsed = parse_broker_csv(req.csv_text)
    if not parsed:
        raise HTTPException(status_code=400, detail="未解析到有效持仓行，请确认包含「证券代码、持仓数量、成本价」列")
    return sync_external_positions(
        user_id=user["user_id"],
        account_source="broker_csv",
        account_label=req.account_label,
        positions=parsed,
        replace_existing=req.replace_existing,
    )
