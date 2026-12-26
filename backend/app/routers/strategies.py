"""量化选股策略广场、按交易日查询真实历史选股快照、策略参数实验室"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth import get_optional_user, require_admin
from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.data.trading_calendar import latest_trading_day
from app.database import get_daily_pick, list_pick_dates, load_strategy_config, save_strategy_config
from app.strategies.live_pipeline import scan_early_live, scan_short_live, scan_tail_live

router = APIRouter(prefix="/api/strategies", tags=["strategies"])

DEMO_DATES = ["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"]

STRATEGY_META = {
    "tail": {
        "title": "尾盘量化选股",
        "subtitle": "尾盘进，早盘出",
        "window_notice": "可用时间：交易日 14:30 之后可查看当日股票；成分股固定时间：15:00。",
        "yesterday_top": [
            {"rank": 1, "code": "000795", "name": "英洛华", "interval_gain": 9.98},
            {"rank": 2, "code": "300258", "name": "精锻科技", "interval_gain": 4.95},
            {"rank": 3, "code": "002245", "name": "蔚蓝锂芯", "interval_gain": 3.70},
        ],
        "history_showcase": [
            {"rank": 1, "masked_code": "301XXX", "selected_date": "11-23", "next_day_high": 11.43},
            {"rank": 2, "masked_code": "600XXX", "selected_date": "12-10", "next_day_high": 10.05},
            {"rank": 3, "masked_code": "603XXX", "selected_date": "11-13", "next_day_high": 10.02},
        ],
    },
    "early": {
        "title": "早盘量化选股",
        "subtitle": "盘前选股，快人一步",
        "window_notice": "可用时间：交易日 09:25 之后可查看当日股票；成分股固定时间：09:25。",
        "yesterday_top": [
            {"rank": 1, "code": "002212", "name": "天融信", "interval_gain": 10.02},
            {"rank": 2, "code": "002439", "name": "启明星辰", "interval_gain": 8.45},
            {"rank": 3, "code": "603009", "name": "北特科技", "interval_gain": 7.86},
        ],
        "history_showcase": [
            {"rank": 1, "masked_code": "300XXX", "selected_date": "12-02", "next_day_high": 25.51},
            {"rank": 2, "masked_code": "002XXX", "selected_date": "12-21", "next_day_high": 23.57},
            {"rank": 3, "masked_code": "002XXX", "selected_date": "11-27", "next_day_high": 22.24},
        ],
    },
    "short": {
        "title": "短线强势股",
        "subtitle": "短线优选 · 快进快出 · 小资金最爱",
        "window_notice": "盘中实时跟踪强势资金与主线龙头，高波动策略请严格遵守止损纪律。",
        "yesterday_top": [
            {"rank": 1, "code": "002212", "name": "天融信", "interval_gain": 10.02},
            {"rank": 2, "code": "002439", "name": "启明星辰", "interval_gain": 8.45},
            {"rank": 3, "code": "002104", "name": "恒宝股份", "interval_gain": 7.50},
        ],
        "history_showcase": [
            {"rank": 1, "masked_code": "002XXX", "selected_date": "12-18", "next_day_high": 16.42},
            {"rank": 2, "masked_code": "300XXX", "selected_date": "12-12", "next_day_high": 14.18},
            {"rank": 3, "masked_code": "603XXX", "selected_date": "12-05", "next_day_high": 11.86},
        ],
    },
}


@router.get("")
def list_strategies(user_id: str = Query("whale_admin")):
    saved = load_strategy_config(user_id, "tail")
    tail_params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS

    tail = scan_tail_live(params=tail_params, save_snapshot=False)
    early = scan_early_live(save_snapshot=False)
    short = scan_short_live(save_snapshot=False)

    return {
        "data_source": tail.get("data_source", "demo_snapshot"),
        "strategies": [
            {
                "key": "tail",
                "title": tail["title"],
                "tags": tail["tags"],
                "win_rate": tail["win_rate"],
                "max_gain": tail["max_gain"],
                "stock_count": len(tail["stocks"]),
            },
            {
                "key": "early",
                "title": early["title"],
                "tags": early["tags"],
                "win_rate": early["win_rate"],
                "max_gain": early["max_gain"],
                "stock_count": len(early["stocks"]),
            },
            {
                "key": "short",
                "title": short["title"],
                "tags": short["tags"],
                "win_rate": short["win_rate"],
                "max_gain": short["max_gain"],
                "stock_count": len(short["stocks"]),
            },
        ],
    }


@router.get("/{strategy_key}")
def get_strategy_detail(
    strategy_key: str,
    trade_date: Optional[str] = Query(None),
    user_id: str = Query("whale_admin"),
    sort_by: Optional[str] = Query("score", description="score/price/pct/amount/next_day_high"),
    sort_order: str = Query("desc", description="asc/desc"),
    refresh: bool = Query(False),
):
    if strategy_key not in STRATEGY_META:
        raise HTTPException(status_code=404, detail="未找到该策略")

    today = latest_trading_day()
    db_dates = list_pick_dates(strategy_key)
    available_dates = sorted(set(db_dates + [today])) if db_dates else sorted(set(DEMO_DATES + [today]))
    target_date = trade_date or available_dates[-1]

    # 优先读取数据库中保存的真实历史日期快照
    snapshot = None if (refresh and target_date == today) else get_daily_pick(target_date, strategy_key)
    if snapshot:
        meta = STRATEGY_META[strategy_key]
        result = {
            **meta,
            "strategy_key": strategy_key,
            "data_source": snapshot["data_source"],
            "win_rate": snapshot["win_rate"],
            "max_gain": snapshot["max_gain"],
            "funnel": snapshot["funnel"],
            "stocks": snapshot["stocks"],
            "intercepted": snapshot["intercepted"],
            "is_locked": snapshot["is_locked"],
            "updated_at": snapshot["updated_at"],
        }
    else:
        if strategy_key == "tail":
            saved = load_strategy_config(user_id, "tail")
            params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS
            result = scan_tail_live(params=params, save_snapshot=False, force_refresh=refresh)
        elif strategy_key == "early":
            result = scan_early_live(save_snapshot=False, force_refresh=refresh)
        else:
            result = scan_short_live(save_snapshot=False, force_refresh=refresh)

    valid_sort = {"score", "price", "pct", "amount", "next_day_high"}
    key = sort_by if sort_by in valid_sort else "score"
    reverse = sort_order != "asc"
    result["stocks"].sort(key=lambda x: x.get(key, 0), reverse=reverse)

    result["trade_date"] = target_date
    result["available_dates"] = available_dates
    return result


@router.get("/tail/presets")
def get_adaptive_presets():
    """获取牛/震/熊三套自适应参数预设 + 根据当前大盘温度自动推荐的预设"""
    from app.config import STRATEGY_PRESETS, select_adaptive_preset
    from app.data.provider import get_live_spot_and_sectors
    from app.strategies.risk_guard import evaluate_market_regime

    spot_res = get_live_spot_and_sectors(force_refresh=False)
    regime = evaluate_market_regime(spot_res["stocks"], spot_res.get("sectors") or {})
    rec = select_adaptive_preset(regime["temperature"])
    return {
        "market_regime": regime,
        "recommended_key": rec["key"],
        "presets": list(STRATEGY_PRESETS.values()),
    }


@router.post("/tail/simulate")
def simulate_tail_strategy(
    params: TailStrategyParams,
    save: bool = Query(False, description="是否保存参数"),
    global_default: bool = Query(False, description="仅管理员：是否覆盖全站默认策略参数"),
    user=Depends(get_optional_user),
):
    """策略参数实验室：任意用户可自由试算；保存时普通会员仅存个人配置，管理员可存全站默认"""
    result = scan_tail_live(params=params, save_snapshot=False, lock_snapshot=False)
    saved_scope = "none"
    if save:
        if not user:
            raise HTTPException(status_code=401, detail="请先登录后再保存策略参数")
        if global_default:
            if user.get("role") != "admin":
                raise HTTPException(status_code=403, detail="仅管理员可修改全站默认策略参数")
            save_strategy_config("whale_admin", "tail", params.model_dump())
            saved_scope = "global_admin"
        else:
            save_strategy_config(user["user_id"], "tail", params.model_dump())
            saved_scope = "personal"
    result["saved"] = save
    result["saved_scope"] = saved_scope
    return result


@router.get("/tail/params")
def get_tail_params(user=Depends(get_optional_user)):
    uid = user["user_id"] if user else "whale_admin"
    saved = load_strategy_config(uid, "tail") or load_strategy_config("whale_admin", "tail")
    params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS
    return {"params": params.model_dump(), "defaults": DEFAULT_TAIL_PARAMS.model_dump()}


@router.post("/tail/backtest")
def backtest_tail_strategy(params: TailStrategyParams):
    """60 日无未来函数历史回测 + T+1(开盘/最高/收盘) & T+3 公开验真账本"""
    from app.data.provider import get_live_spot_and_sectors, get_stock_with_kline_and_intraday
    from app.data.seed_data import build_seed_universe
    from app.strategies.backtester import run_historical_backtest

    spot_res = get_live_spot_and_sectors(force_refresh=False)
    pool = []
    if spot_res["source"] == "eastmoney_live":
        cands = [
            s
            for s in spot_res["stocks"]
            if params.market_cap_min <= s["market_cap"] <= params.market_cap_max
        ][:16]
        for s in cands:
            enriched = get_stock_with_kline_and_intraday(s["code"], s)
            if enriched and enriched.get("klines"):
                pool.append(enriched)
    if len(pool) < 6:
        pool = build_seed_universe()

    report = run_historical_backtest(pool, params=params)
    report["data_source"] = spot_res["source"]
    report["tested_stocks"] = len(pool)
    return report


@router.post("/tail/push")
def push_tail_decision(_admin=Depends(require_admin)):
    """仅管理员：生成并推送「决策仪表盘」至已配置的企微 / 飞书 / 钉钉 / Server酱"""
    from app.services.notifier import push_decision_dashboard

    saved = load_strategy_config("whale_admin", "tail")
    params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS
    res = scan_tail_live(params=params, save_snapshot=False)
    push_res = push_decision_dashboard(res)
    return {"ok": True, **push_res}
