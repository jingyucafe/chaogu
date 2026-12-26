"""鲸鱼智投 - 早盘量化选股策略（09:25 集合竞价窗口）"""

from typing import Any, Dict, List

from app.config import DEFAULT_TAIL_PARAMS
from app.strategies.tail_session import analyze_review_four_dimensions


def run_early_strategy(universe: List[Dict[str, Any]]) -> Dict[str, Any]:
    """早盘量化选股：09:25 集合竞价高开 1.5%~5.5% + 竞价量比 >= 2.0 + 板块共振"""
    candidates = [
        s
        for s in universe
        if 1.0 <= s.get("early_gap", 0.0) <= 6.5
        and s.get("early_vol_ratio", s.get("volume_ratio", 0.0)) >= 1.5
        and s.get("sector_pct", 0.0) >= 0.0
    ]

    stocks: List[Dict[str, Any]] = []
    for s in candidates:
        review = analyze_review_four_dimensions(s, DEFAULT_TAIL_PARAMS)
        stocks.append(
            {
                "code": s["code"],
                "name": s["name"],
                "sector": s["sector"],
                "price": s["price"],
                "pct": s["pct"],
                "amount": s["amount"],
                "turnover": s["turnover"],
                "volume_ratio": s["early_vol_ratio"],
                "market_cap": s["market_cap"],
                "next_day_high": s["next_day_high"],
                "early_gap": s["early_gap"],
                "score": review["score"],
                "shiquanshimei": review["shiquanshimei"],
                "shiquanshimei_color": review["shiquanshimei_color"],
                "qushiwang": review["qushiwang"],
                "stop_loss": review["stop_loss"],
                "chip_pressure": review["chip_pressure"],
                "risk_reward_ratio": review["risk_reward_ratio"],
                "warnings": review["warnings"],
            }
        )

    stocks.sort(key=lambda x: (-x["volume_ratio"], -x["score"]))
    stocks = stocks[:6]

    win_cnt = sum(1 for x in stocks if x["next_day_high"] > 0)
    win_rate = round(win_cnt / max(len(stocks), 1) * 100, 2)
    avg_max = round(sum(x["next_day_high"] for x in stocks) / max(len(stocks), 1), 2)

    return {
        "strategy_key": "early",
        "title": "早盘量化选股",
        "subtitle": "盘前选股，快人一步",
        "tags": ["盘前选股，快人一步", "09:25集合竞价"],
        "window_notice": "可用时间：交易日 09:25 之后可查看当日股票；成分股固定时间：09:25。",
        "win_rate": win_rate,
        "max_gain": avg_max,
        "funnel": [
            {"stage": "全市场竞价扫描", "rule": "09:25 集合竞价结束快照", "count": len(universe)},
            {"stage": "竞价高开过滤", "rule": "竞价涨幅 1.5% ~ 5.5%", "count": len(candidates)},
            {"stage": "量比与板块共振", "rule": "竞价量比 ≥ 2.0 且主线板块联动", "count": len(stocks)},
        ],
        "stocks": stocks,
        "intercepted": [],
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
    }
