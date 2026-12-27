"""鲸鱼智投 - 北京时间交易日自动定时调度器（APScheduler）

交易日（周一至周五，Asia/Shanghai）全自动调度表：
- 每 3 分钟（08:00-22:00）：刷新 7x24 / 财经 / 公司 / 基金 实时快讯
- 08:00：自动汇总生成当日「财经早读」
- 09:25：集合竞价结束，运行并锁定「早盘量化选股」当日成分股
- 14:30：执行你手写笔记的「尾盘 8 条规则」初选扫描
- 15:00：收盘锁定「尾盘量化选股」当日最终成分股
- 15:15：盘后自动核算前一个交易日入选股的真实「次日最高涨幅」「最新涨跌比」「最大涨跌幅」
- 16:00：基于当日真实盘面生成「首席观点」
- 17:30：抓取真实龙虎榜与涨停连板天梯，生成「龙虎榜复盘」
"""

import os
from typing import Any, Dict, List, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.database import load_strategy_config
from app.services.content_generator import (
    generate_daily_chief_insight,
    generate_daily_lhb_review,
    generate_daily_morning_brief,
    refresh_all_news,
)
from app.strategies.live_pipeline import (
    evaluate_previous_day_performance,
    scan_early_live,
    scan_short_live,
    scan_tail_live,
)

_SCHEDULER: Optional[BackgroundScheduler] = None


def _load_admin_tail_params() -> TailStrategyParams:
    saved = load_strategy_config("whale_admin", "tail")
    return TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS


def _skip_if_holiday(job_name: str, force: bool = False) -> bool:
    if force:
        return False
    from app.data.trading_calendar import is_a_share_trading_day
    from app.database import record_job_run

    if not is_a_share_trading_day():
        record_job_run(job_name, "skipped_holiday", "calendar", "A股法定节假日/周末休市，自动跳过防脏数据")
        return True
    return False


def job_refresh_news() -> Dict[str, Any]:
    return refresh_all_news()


def job_morning_brief(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("morning_brief", force):
        return {"skipped": True}
    return generate_daily_morning_brief()


def job_early_lock(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("early_lock", force):
        return {"skipped": True}
    from app.services.notifier import push_decision_dashboard

    res = scan_early_live(save_snapshot=True, lock_snapshot=True, force_refresh=True)
    push_decision_dashboard(res)
    return res


def job_tail_scan(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("tail_scan", force):
        return {"skipped": True}
    from app.services.notifier import push_decision_dashboard

    res = scan_tail_live(
        params=_load_admin_tail_params(),
        save_snapshot=True,
        lock_snapshot=False,
        force_refresh=True,
    )
    push_decision_dashboard(res)
    return res


def job_tail_lock(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("tail_lock", force):
        return {"skipped": True}
    res = scan_tail_live(
        params=_load_admin_tail_params(),
        save_snapshot=True,
        lock_snapshot=True,
        force_refresh=True,
    )
    scan_short_live(save_snapshot=True, force_refresh=False)
    return res


def job_evaluate_next_day(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("evaluate_next_day", force):
        return {"skipped": True}
    return evaluate_previous_day_performance()


def job_chief_insight(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("chief_insight", force):
        return {"skipped": True}
    tail = scan_tail_live(params=_load_admin_tail_params(), save_snapshot=False, force_refresh=False)
    return generate_daily_chief_insight(tail_summary=tail)


def job_lhb_review(force: bool = False) -> Dict[str, Any]:
    if _skip_if_holiday("lhb_review", force):
        return {"skipped": True}
    return generate_daily_lhb_review()


def job_feishu_daily_sync(force: bool = False) -> Dict[str, Any]:
    """交易日自动将尾盘选股、三大深度复盘结论与券商持仓预警同步至飞书多维表格与群卡片"""
    if _skip_if_holiday("feishu_sync", force):
        return {"skipped": True}
    from app.data.seed_data import RESEARCH_COLUMNS
    from app.database import list_db_research_articles
    from app.services.broker_sync import get_enriched_positions_summary
    from app.services.feishu_sync import sync_daily_to_feishu

    tail_res = scan_tail_live(params=_load_admin_tail_params(), save_snapshot=False, force_refresh=False)
    col_titles = {"morning": "财经早读", "chief": "首席观点", "lhb": "龙虎榜复盘"}
    arts = []
    for k, title in col_titles.items():
        rows = list_db_research_articles(k, limit=1)
        art = rows[0] if rows else RESEARCH_COLUMNS[k]["articles"][0]
        arts.append({"column_key": k, "column_title": title, "article": art})
    port = get_enriched_positions_summary("whale_admin")
    alerts = [p for p in port["open_positions"] if p["alert"]["level"] in ("stop_loss", "take_profit", "near_stop")]
    return sync_daily_to_feishu(tail_res, arts, broker_alerts=alerts)


def run_manual_sync(scope: str = "all") -> Dict[str, Any]:
    """手动一键全量或分项实时同步（强制执行不受休市跳过限制）"""
    results: Dict[str, Any] = {}
    if scope in ("all", "news"):
        results["news"] = job_refresh_news()
    if scope in ("all", "strategies"):
        tail_res = job_tail_scan(force=True)
        results["tail"] = {
            "count": len(tail_res["stocks"]),
            "data_source": tail_res.get("data_source", "auto"),
        }
        early_res = scan_early_live(save_snapshot=True, lock_snapshot=False, force_refresh=False)
        short_res = scan_short_live(save_snapshot=True, force_refresh=False)
        results["early"] = {"count": len(early_res["stocks"]), "data_source": early_res["data_source"]}
        results["short"] = {"count": len(short_res["stocks"]), "data_source": short_res["data_source"]}
    if scope in ("all", "research"):
        results["morning"] = generate_daily_morning_brief()["title"]
        results["chief"] = generate_daily_chief_insight()["title"]
        results["lhb"] = generate_daily_lhb_review()["title"]
    if scope in ("all", "feishu"):
        results["feishu"] = job_feishu_daily_sync(force=True)
    if scope == "evaluate":
        results["evaluated"] = job_evaluate_next_day(force=True)
    return results


def start_scheduler() -> Optional[BackgroundScheduler]:
    global _SCHEDULER
    if os.environ.get("DISABLE_SCHEDULER", "0") == "1":
        return None
    if _SCHEDULER is not None and _SCHEDULER.running:
        return _SCHEDULER

    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    # 1. 每 3 分钟刷新 7x24 与三频道新闻（每天 08:00-22:59）
    scheduler.add_job(job_refresh_news, CronTrigger(hour="8-22", minute="*/3", timezone="Asia/Shanghai"), id="refresh_news", replace_existing=True)
    # 2. 交易日 08:00 财经早读
    scheduler.add_job(job_morning_brief, CronTrigger(day_of_week="mon-fri", hour=8, minute=0, timezone="Asia/Shanghai"), id="morning_brief", replace_existing=True)
    # 3. 交易日 09:25 早盘选股锁定
    scheduler.add_job(job_early_lock, CronTrigger(day_of_week="mon-fri", hour=9, minute=25, timezone="Asia/Shanghai"), id="early_lock", replace_existing=True)
    # 4. 交易日 14:30 尾盘8条规则初选
    scheduler.add_job(job_tail_scan, CronTrigger(day_of_week="mon-fri", hour=14, minute=30, timezone="Asia/Shanghai"), id="tail_scan", replace_existing=True)
    # 5. 交易日 14:36 自动同步尾盘选股与持仓预警至飞书
    scheduler.add_job(job_feishu_daily_sync, CronTrigger(day_of_week="mon-fri", hour=14, minute=36, timezone="Asia/Shanghai"), id="feishu_tail_sync", replace_existing=True)
    # 6. 交易日 15:00 尾盘成分股锁定
    scheduler.add_job(job_tail_lock, CronTrigger(day_of_week="mon-fri", hour=15, minute=0, timezone="Asia/Shanghai"), id="tail_lock", replace_existing=True)
    # 7. 交易日 15:15 核算前一日入选股真实次日最高涨幅
    scheduler.add_job(job_evaluate_next_day, CronTrigger(day_of_week="mon-fri", hour=15, minute=15, timezone="Asia/Shanghai"), id="evaluate_next_day", replace_existing=True)
    # 8. 交易日 16:00 首席观点自动生成
    scheduler.add_job(job_chief_insight, CronTrigger(day_of_week="mon-fri", hour=16, minute=0, timezone="Asia/Shanghai"), id="chief_insight", replace_existing=True)
    # 9. 交易日 17:30 龙虎榜与连板天梯复盘
    scheduler.add_job(job_lhb_review, CronTrigger(day_of_week="mon-fri", hour=17, minute=30, timezone="Asia/Shanghai"), id="lhb_review", replace_existing=True)
    # 10. 交易日 17:36 自动同步盘后完整复盘（早读/首席/龙虎榜）至飞书多维表格与群卡片
    scheduler.add_job(job_feishu_daily_sync, CronTrigger(day_of_week="mon-fri", hour=17, minute=36, timezone="Asia/Shanghai"), id="feishu_eod_sync", replace_existing=True)

    scheduler.start()
    _SCHEDULER = scheduler
    return scheduler


def stop_scheduler() -> None:
    global _SCHEDULER
    if _SCHEDULER is not None and _SCHEDULER.running:
        _SCHEDULER.shutdown(wait=False)
    _SCHEDULER = None


def list_scheduled_jobs() -> List[Dict[str, Any]]:
    if _SCHEDULER is None or not _SCHEDULER.running:
        return []
    return [
        {
            "id": j.id,
            "next_run_time": j.next_run_time.isoformat() if j.next_run_time else None,
        }
        for j in _SCHEDULER.get_jobs()
    ]
