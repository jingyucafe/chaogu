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


@router.get("/sources")
def data_sources_status():
    """查看多源行情适配器状态（内置免费源 / Tushare Pro / AkShare / 聚宽 / Choice）"""
    from app.data.multi_source_adapter import get_multi_source_adapter

    return get_multi_source_adapter().status()


@router.post("/feishu")
def trigger_feishu_sync(_admin=Depends(require_admin)):
    """仅管理员可手动触发飞书多维表格（Bitable）与群交互卡片同步"""
    from app.scheduler import job_feishu_daily_sync

    return job_feishu_daily_sync(force=True)


@router.post("/run")
def trigger_sync(
    scope: str = Query("all", description="all / news / strategies / research / evaluate / feishu"),
    _admin=Depends(require_admin),
):
    """仅管理员可触发全量实时同步，防止外部恶意刷爆行情源"""
    res = run_manual_sync(scope=scope)
    return {"ok": True, "scope": scope, "results": res}
