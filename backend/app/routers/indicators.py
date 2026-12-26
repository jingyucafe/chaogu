"""特色指标诊股（十全十美 / 趋势王）与个股深度诊断接口（全面适配实时全市场行情）"""

from fastapi import APIRouter, HTTPException, Query

from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.data.provider import get_stock_by_code, get_stock_universe
from app.database import load_strategy_config
from app.indicators.qushiwang import compute_qushiwang
from app.indicators.shiquanshimei import compute_shiquanshimei
from app.strategies.tail_session import analyze_review_four_dimensions

router = APIRouter(prefix="/api", tags=["indicators"])

SQSM_GUIDE = [
    {"color": "#E83838", "title": "红色关注区", "desc": "均线转强多头、量能温和放大且所处位置合理，代表具备短线关注与低吸条件。"},
    {"color": "#8B5CF6", "title": "紫色减仓区", "desc": "短线连续拉升后乖离偏大或出现高位放量滞涨，提示逢高分批锁利减仓。"},
    {"color": "#F59E0B", "title": "黄色离场区", "desc": "股价有效跌破短线支撑均线且趋势走弱，提示果断止损离场控制回撤。"},
]

QSW_GUIDE = [
    {"color": "#E83838", "title": "主升擒龙", "desc": "快线强势上穿并远离慢线，股价沿通道上轨加速推进，适合顺势持股与回踩快线跟踪。"},
    {"color": "#F97316", "title": "多头蓄势", "desc": "处于多头结构但尚未加速，关注放量突破上轨时的主升启动点。"},
    {"color": "#10B981", "title": "趋势走弱", "desc": "快慢线死叉或跌破通道下轨，控制仓位切忌逆势抄底。"},
]


@router.get("/indicators/{indicator_key}")
def get_indicator_overview(indicator_key: str):
    u_res = get_stock_universe()
    universe = u_res["stocks"]
    is_live = u_res["source"] == "eastmoney_live"

    if indicator_key == "shiquanshimei":
        title = "十全十美"
        slogan = "红色关注 · 紫色减仓 · 黄色离场 · 一目了然"
        guide = SQSM_GUIDE
        default_codes = ["002472", "603009", "002017", "300258", "603307", "001326", "000795", "002245"]
    elif indicator_key == "qushiwang":
        title = "趋势王"
        slogan = "主升擒龙 · 趋势为王"
        guide = QSW_GUIDE
        default_codes = ["002086", "002017", "603221", "002101", "002472", "603009", "002439", "002212"]
    else:
        raise HTTPException(status_code=404, detail="未知指标")

    hot_stocks = []
    if is_live:
        # 实盘模式下「大家都在看」动态展示当日成交最活跃/趋势最强热股
        ranked = sorted(
            [s for s in universe if s.get("amount", 0) >= 3.0],
            key=lambda x: (-x["pct"], -x["amount"]) if indicator_key == "qushiwang" else (-x["amount"], -x["pct"]),
        )[:8]
        for s in ranked:
            hot_stocks.append(
                {
                    "code": s["code"],
                    "name": s["name"],
                    "pct": s["pct"],
                    "sector": s["sector"],
                    "hot": s["pct"] >= 4.0,
                }
            )
    else:
        stock_map = {s["code"]: s for s in universe}
        for c in default_codes:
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
        "data_source": u_res["source"],
        "guide": guide,
        "hot_stocks": hot_stocks,
    }


@router.get("/stocks/{code}/diagnosis")
def get_stock_diagnosis(code: str, user_id: str = Query("whale_admin")):
    """个股深度诊断：返回真实60日K线 + 十全十美信号序列 + 趋势王通道序列 + 复选4维体检 + 筹码止损位"""
    stock = get_stock_by_code(code)
    if not stock:
        raise HTTPException(status_code=404, detail="未找到该股票")

    saved = load_strategy_config(user_id, "tail")
    params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS

    sqsm = compute_shiquanshimei(stock["klines"])
    qsw = compute_qushiwang(stock["klines"])
    review = analyze_review_four_dimensions(stock, params, enable_red_flag_check=True)
    from app.services.ai_debate import run_ai_bull_bear_debate

    ai_debate = run_ai_bull_bear_debate(stock, review)

    return {
        "data_source": stock.get("data_source", "demo_snapshot"),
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
        "cyq": review["cyq"],
        "red_flag": review["red_flag"],
        "ai_debate": ai_debate,
        "review": review,
    }
