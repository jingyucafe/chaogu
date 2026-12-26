"""实时同步控制与调度运行状态查询接口"""

from fastapi import APIRouter, Query

from app.data.provider import get_live_spot_and_sectors
from app.database import get_recent_job_runs
from app.scheduler import list_scheduled_jobs, run_manual_sync

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.get("/status")
def sync_status():
    spot_meta = get_live_spot_and_sectors(force_refresh=False)
    return {
        "data_source": spot_meta["source"],
        "stock_pool_size": len(spot_meta["stocks"]),
        "scheduled_jobs": list_scheduled_jobs(),
        "recent_runs": get_recent_job_runs(limit=10),
    }


@router.post("/run")
def trigger_sync(
    scope: str = Query("all", description="all / news / strategies / research / evaluate"),
):
    """手动触发立即拉取实时A股行情、7x24快讯或生成当日投研复盘"""
    res = run_manual_sync(scope=scope)
    return {"ok": True, "scope": scope, "results": res}
