"""特色指标诊股（十全十美 / 趋势王）与个股深度诊断接口"""

from fastapi import APIRouter, HTTPException, Query

from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.data.provider import get_stock_by_code, get_stock_universe
from app.database import load_strategy_config
from app.indicators.qushiwang import compute_qushiwang
from app.indicators.shiquanshimei import compute_shiquanshimei
from app.strategies.tail_session import analyze_review_four_dimensions

router = APIRouter(prefix="/api", tags=["indicators"])


@router.get("/indicators/{indicator_key}")
def get_indicator_overview(indicator_key: str):
    universe = get_stock_universe()["stocks"]
    if indicator_key == "shiquanshimei":
        hot_codes = ["002472", "603009", "002017", "300258", "603307", "001326", "000795", "002245"]
        title = "十全十美"
        slogan = "红色关注 · 紫色减仓 · 黄色离场 · 一目了然"
        guide = compute_shiquanshimei(universe[0]["klines"])["guide"]
    elif indicator_key == "qushiwang":
        hot_codes = ["002086", "002017", "603221", "002101", "002472", "603009", "002439", "002212"]
        title = "趋势王"
        slogan = "主升擒龙 · 趋势为王"
        guide = compute_qushiwang(universe[0]["klines"])["guide"]
    else:
        raise HTTPException(status_code=404, detail="未知指标")

    stock_map = {s["code"]: s for s in universe}
    hot_stocks = []
    for c in hot_codes:
        s = stock_map.get(c)
        if s:
            hot_stocks.append(
                {
                    "code": s["code"],
                    "name": s["name"],
                    "pct": s["pct"],
                    "sector": s["sector"],
                    "hot": s["pct"] >= 4.0,
                }
            )

    return {
        "key": indicator_key,
        "title": title,
        "slogan": slogan,
        "guide": guide,
        "hot_stocks": hot_stocks,
    }


@router.get("/stocks/{code}/diagnosis")
def get_stock_diagnosis(code: str, user_id: str = Query("whale_admin")):
    """个股深度诊断：返回60日K线 + 十全十美信号序列 + 趋势王通道序列 + 复选4维体检 + 筹码止损位"""
    stock = get_stock_by_code(code)
    if not stock:
        raise HTTPException(status_code=404, detail="未找到该股票")

    saved = load_strategy_config(user_id, "tail")
    params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS

    sqsm = compute_shiquanshimei(stock["klines"])
    qsw = compute_qushiwang(stock["klines"])
    review = analyze_review_four_dimensions(stock, params)

    return {
        "stock": {
            "code": stock["code"],
            "name": stock["name"],
            "sector": stock["sector"],
            "sector_pct": stock["sector_pct"],
            "price": stock["price"],
            "pct": stock["pct"],
            "volume_ratio": stock["volume_ratio"],
            "turnover": stock["turnover"],
            "market_cap": stock["market_cap"],
            "amount": stock["amount"],
        },
        "klines": stock["klines"][-35:],
        "intraday": stock["intraday"],
        "shiquanshimei": {
            "current": sqsm["current_signal"],
            "series": sqsm["series"][-35:],
            "guide": sqsm["guide"],
        },
        "qushiwang": {
            "current": qsw["current_trend"],
            "series": qsw["series"][-35:],
            "guide": qsw["guide"],
        },
        "review": review,
    }
