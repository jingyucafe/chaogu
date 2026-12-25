"""量化选股策略广场、按交易日查询选股池、策略参数实验室（支持实时调参重跑与保存）"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.data.provider import get_stock_universe
from app.database import load_strategy_config, save_strategy_config
from app.strategies.early_session import run_early_strategy
from app.strategies.short_momentum import run_short_momentum_strategy
from app.strategies.tail_session import run_tail_strategy

router = APIRouter(prefix="/api/strategies", tags=["strategies"])

AVAILABLE_DATES = ["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"]


@router.get("")
def list_strategies(user_id: str = Query("whale_admin")):
    universe = get_stock_universe()["stocks"]
    saved = load_strategy_config(user_id, "tail")
    tail_params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS

    tail = run_tail_strategy(universe, tail_params)
    early = run_early_strategy(universe)
    short = run_short_momentum_strategy(universe)

    return {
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
        ]
    }


@router.get("/{strategy_key}")
def get_strategy_detail(
    strategy_key: str,
    trade_date: str = Query("2026-12-25"),
    user_id: str = Query("whale_admin"),
    sort_by: Optional[str] = Query("score", description="score/price/pct/amount/next_day_high"),
    sort_order: str = Query("desc", description="asc/desc"),
):
    universe = get_stock_universe()["stocks"]
    if strategy_key == "tail":
        saved = load_strategy_config(user_id, "tail")
        params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS
        result = run_tail_strategy(universe, params)
    elif strategy_key == "early":
        result = run_early_strategy(universe)
    elif strategy_key == "short":
        result = run_short_momentum_strategy(universe)
    else:
        raise HTTPException(status_code=404, detail="未找到该策略")

    # 按日期提供轻微历史回看模拟偏移（真实实盘时从历史快照表读取）
    if trade_date not in AVAILABLE_DATES:
        trade_date = AVAILABLE_DATES[-1]
    date_idx = AVAILABLE_DATES.index(trade_date)
    if date_idx < len(AVAILABLE_DATES) - 1:
        shift = (len(AVAILABLE_DATES) - 1 - date_idx) * 0.35
        for item in result["stocks"]:
            item["next_day_high"] = round(item["next_day_high"] + shift, 2)

    valid_sort = {"score", "price", "pct", "amount", "next_day_high"}
    key = sort_by if sort_by in valid_sort else "score"
    reverse = sort_order != "asc"
    result["stocks"].sort(key=lambda x: x.get(key, 0), reverse=reverse)

    result["trade_date"] = trade_date
    result["available_dates"] = AVAILABLE_DATES
    return result


@router.post("/tail/simulate")
def simulate_tail_strategy(
    params: TailStrategyParams,
    user_id: str = Query("whale_admin"),
    save: bool = Query(False, description="是否保存为当前用户的默认尾盘策略参数"),
):
    """策略参数实验室：在线调整 8 条规则参数并立即重新运行漏斗筛选"""
    universe = get_stock_universe()["stocks"]
    result = run_tail_strategy(universe, params)
    if save:
        save_strategy_config(user_id, "tail", params.model_dump())
    result["saved"] = save
    return result


@router.get("/tail/params")
def get_tail_params(user_id: str = Query("whale_admin")):
    saved = load_strategy_config(user_id, "tail")
    params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS
    return {"params": params.model_dump(), "defaults": DEFAULT_TAIL_PARAMS.model_dump()}
