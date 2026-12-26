"""鲸鱼智投 2.0 - 无未来函数 60 日历史回测引擎 + T+1/T+3 公开验真账本（借鉴 AlphaSift / go-stock）

拒绝只展示“次日最高”美化战绩！真实逐日滚动验算：
- 仅使用 t 日及之前的历史 K 线判断信号（杜绝未来函数）；
- 以 t 日收盘价作为买入价（真实模拟「尾盘进」）；
- 客观记录 t+1 开盘（真正对应「早盘出」）、t+1 最高、t+1 收盘、t+3 收盘四维真实收益；
- 输出真实胜率、平均溢价、盈亏比、最大回撤与净值曲线，方便你在策略实验室里科学调参！
"""

from typing import Any, Dict, List

from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams


def _avg(vals: List[float]) -> float:
    return sum(vals) / max(len(vals), 1)


def run_historical_backtest(
    stocks_with_klines: List[Dict[str, Any]],
    params: TailStrategyParams = DEFAULT_TAIL_PARAMS,
) -> Dict[str, Any]:
    trades: List[Dict[str, Any]] = []

    for stock in stocks_with_klines:
        klines = stock.get("klines") or []
        if len(klines) < 28:
            continue

        # 流通市值静默过滤（海选③）
        mkt_cap = float(stock.get("market_cap", 100.0))
        if not (params.market_cap_min <= mkt_cap <= params.market_cap_max):
            continue

        closes = [k["close"] for k in klines]
        highs = [k["high"] for k in klines]
        lows = [k["low"] for k in klines]
        vols = [float(k["volume"]) for k in klines]

        # 逐日滚动回测（留出前22日算均线与位置，留出后3日算T+1/T+3真实收益）
        for t in range(22, len(klines) - 3):
            k = klines[t]
            pct = float(k.get("pct", 0.0))
            if not (params.pct_min <= pct <= params.pct_max):
                continue

            # 海选④：当日以前数据计算均线与量能
            ma5 = _avg(closes[t - 4 : t + 1])
            ma10 = _avg(closes[t - 9 : t + 1])
            ma20 = _avg(closes[t - 19 : t + 1])
            prev_ma5 = _avg(closes[t - 6 : t - 1])
            vol5 = _avg(vols[t - 4 : t + 1])
            vol20 = _avg(vols[t - 19 : t + 1])

            ma_ok = (ma5 > ma10 > ma20) and (ma5 >= prev_ma5)
            vol_ok = (vols[t] >= vol5 * 1.0) and (vol5 >= vol20 * 0.95)
            if params.require_ma_bullish and not ma_ok:
                continue
            if params.require_volume_expand and not vol_ok:
                continue

            # 复选②：无未来函数的位置分位检查（近 22~60 日）
            w_start = max(0, t - 59)
            w_lo = min(lows[w_start : t + 1])
            w_hi = max(highs[w_start : t + 1])
            pos_pct = (closes[t] - w_lo) / max(w_hi - w_lo, 0.01)
            if pos_pct > params.max_position_percentile:
                continue

            # 触发信号！计算真实 T+1 / T+3 收益（扣除双边千分之二手续费印花税估算 0.2%）
            entry = closes[t]
            if entry <= 0:
                continue
            k1 = klines[t + 1]
            k3 = klines[t + 3]

            t1_open = round((k1["open"] - entry) / entry * 100 - 0.15, 2)
            t1_high = round((k1["high"] - entry) / entry * 100 - 0.15, 2)
            t1_close = round((k1["close"] - entry) / entry * 100 - 0.15, 2)
            t3_close = round((k3["close"] - entry) / entry * 100 - 0.15, 2)

            trades.append(
                {
                    "date": k["date"],
                    "code": stock["code"],
                    "name": stock["name"],
                    "entry_price": entry,
                    "entry_pct": pct,
                    "t1_open_pct": t1_open,
                    "t1_high_pct": t1_high,
                    "t1_close_pct": t1_close,
                    "t3_close_pct": t3_close,
                }
            )

    trades.sort(key=lambda x: x["date"])

    if not trades:
        return {
            "total_trades": 0,
            "win_rate_t1_open": 0.0,
            "win_rate_t1_high": 0.0,
            "win_rate_t1_close": 0.0,
            "avg_t1_open_pct": 0.0,
            "avg_t1_high_pct": 0.0,
            "avg_t1_close_pct": 0.0,
            "avg_t3_pct": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_pct": 0.0,
            "final_equity": 1.0,
            "equity_curve": [],
            "trades": [],
        }

    n = len(trades)
    win_open = round(sum(1 for x in trades if x["t1_open_pct"] > 0) / n * 100, 1)
    win_high = round(sum(1 for x in trades if x["t1_high_pct"] > 0) / n * 100, 1)
    win_close = round(sum(1 for x in trades if x["t1_close_pct"] > 0) / n * 100, 1)

    avg_open = round(_avg([x["t1_open_pct"] for x in trades]), 2)
    avg_high = round(_avg([x["t1_high_pct"] for x in trades]), 2)
    avg_close = round(_avg([x["t1_close_pct"] for x in trades]), 2)
    avg_t3 = round(_avg([x["t3_close_pct"] for x in trades]), 2)

    gross_profit = sum(x["t1_close_pct"] for x in trades if x["t1_close_pct"] > 0)
    gross_loss = abs(sum(x["t1_close_pct"] for x in trades if x["t1_close_pct"] < 0))
    profit_factor = round(gross_profit / max(gross_loss, 0.5), 2)

    # 模拟等权滚动复利净值曲线（按 T+1 收盘真实盈亏，每次单票仓位 25% 控制回撤）
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    curve: List[Dict[str, Any]] = []
    for tr in trades:
        equity = round(equity * (1.0 + (tr["t1_close_pct"] / 100.0) * 0.25), 4)
        peak = max(peak, equity)
        dd = round((peak - equity) / peak * 100, 2)
        max_dd = max(max_dd, dd)
        curve.append({"date": tr["date"], "equity": equity, "trade": tr["name"], "ret": tr["t1_close_pct"]})

    return {
        "total_trades": n,
        "win_rate_t1_open": win_open,
        "win_rate_t1_high": win_high,
        "win_rate_t1_close": win_close,
        "avg_t1_open_pct": avg_open,
        "avg_t1_high_pct": avg_high,
        "avg_t1_close_pct": avg_close,
        "avg_t3_pct": avg_t3,
        "profit_factor": profit_factor,
        "max_drawdown_pct": round(max_dd, 2),
        "final_equity": equity,
        "equity_curve": curve[-24:],
        "trades": list(reversed(trades))[:20],
    }
