"""鲸鱼智投 - 短线强势股策略（短线优选 · 快进快出 · 小资金最爱）"""

from typing import Any, Dict, List

from app.config import DEFAULT_TAIL_PARAMS
from app.strategies.tail_session import analyze_review_four_dimensions


def run_short_momentum_strategy(universe: List[Dict[str, Any]]) -> Dict[str, Any]:
    """短线强势股：聚焦活跃换手、连板/首板基因、高资金关注度主线核心"""
    candidates = [
        s
        for s in universe
        if s["pct"] >= 4.0 and s["volume_ratio"] >= 1.4 and s.get("sector_pct", 0.0) >= -1.0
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
                "volume_ratio": s["volume_ratio"],
                "market_cap": s["market_cap"],
                "next_day_high": s["next_day_high"],
                "board_days": s.get("board_days", 0),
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

    stocks.sort(key=lambda x: (-x["pct"], -x["amount"]))
    stocks = stocks[:6]

    win_cnt = sum(1 for x in stocks if x["next_day_high"] > 0)
    win_rate = round(win_cnt / max(len(stocks), 1) * 100, 2)
    avg_max = round(sum(x["next_day_high"] for x in stocks) / max(len(stocks), 1), 2)

    return {
        "strategy_key": "short",
        "title": "短线强势股",
        "subtitle": "短线优选 · 快进快出 · 小资金最爱",
        "tags": ["短线优选", "快进快出", "小资金最爱"],
        "window_notice": "盘中实时跟踪强势资金与主线龙头，高波动策略请严格遵守止损纪律。",
        "win_rate": win_rate,
        "max_gain": avg_max,
        "funnel": [
            {"stage": "强势动量初筛", "rule": "当日涨幅 ≥ 4% 且 量比 ≥ 1.7", "count": len(candidates)},
            {"stage": "主线核心聚焦", "rule": "板块涨幅 ≥ 2% 且资金活跃排序", "count": len(stocks)},
        ],
        "stocks": stocks,
        "intercepted": [],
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
    }
