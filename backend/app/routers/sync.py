"""实时同步控制与调度运行状态查询接口（3.0：接入交易日历状态与管理员权限保护）"""

from fastapi import APIRouter, Depends, Query

from app.auth import require_admin
from app.data.provider import get_live_spot_and_sectors
from app.data.trading_calendar import get_trading_session_status
from app.database import get_recent_job_runs
from app.scheduler import list_scheduled_jobs, run_manual_sync

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.get("/status")
def sync_status():
    spot_meta = get_live_spot_and_sectors(force_refresh=False)
    return {
        "data_source": spot_meta["source"],
        "stock_pool_size": len(spot_meta["stocks"]),
        "trading_session": get_trading_session_status(),
        "scheduled_jobs": list_scheduled_jobs(),
        "recent_runs": get_recent_job_runs(limit=10),
    }


@router.post("/run")
def trigger_sync(
    scope: str = Query("all", description="all / news / strategies / research / evaluate"),
    _admin=Depends(require_admin),
):
    """仅管理员可触发全量实时同步，防止外部恶意刷爆行情源"""
    res = run_manual_sync(scope=scope)
    return {"ok": True, "scope": scope, "results": res}
