"""鲸鱼智投 - 特色指标「十全十美」计算引擎

信号定义（完全对应小程序视觉与实战逻辑）：
- 红色（关注 / buy）：多周期均线企稳多头 + MACD/量能共振转强 + 位于中低位安全区
- 紫色（减仓 / reduce）：短期乖离率过大 / RSI 严重超买 / 高位放量滞涨，提示逢高减仓
- 黄色（离场 / exit）：跌破关键短线支撑线（MA10）或死叉破位，提示果断离场防守
- 灰色（观望 / hold）：震荡整理期，等待方向明朗
"""

from typing import Any, Dict, List


def _sma(values: List[float], window: int) -> List[float]:
    out: List[float] = []
    for i in range(len(values)):
        start = max(0, i - window + 1)
        seg = values[start : i + 1]
        out.append(round(sum(seg) / len(seg), 3))
    return out


def _rsi(closes: List[float], period: int = 14) -> List[float]:
    rsis: List[float] = []
    for i in range(len(closes)):
        if i == 0:
            rsis.append(50.0)
            continue
        start = max(1, i - period + 1)
        gains, losses = [], []
        for j in range(start, i + 1):
            diff = closes[j] - closes[j - 1]
            gains.append(max(diff, 0.0))
            losses.append(max(-diff, 0.0))
        avg_g = sum(gains) / len(gains)
        avg_l = sum(losses) / len(losses)
        if avg_l == 0:
            rsis.append(85.0 if avg_g > 0 else 50.0)
        else:
            rs = avg_g / avg_l
            rsis.append(round(100 - 100 / (1 + rs), 2))
    return rsis


def compute_shiquanshimei(klines: List[Dict[str, Any]]) -> Dict[str, Any]:
    closes = [k["close"] for k in klines]
    vols = [float(k["volume"]) for k in klines]
    highs = [k["high"] for k in klines]
    lows = [k["low"] for k in klines]

    ma5 = _sma(closes, 5)
    ma10 = _sma(closes, 10)
    ma20 = _sma(closes, 20)
    vol5 = _sma(vols, 5)
    rsi14 = _rsi(closes, 14)

    signals: List[Dict[str, Any]] = []
    for i, k in enumerate(klines):
        c = closes[i]
        bias20 = ((c - ma20[i]) / ma20[i] * 100) if ma20[i] > 0 else 0.0
        upper_shadow = (highs[i] - max(k["open"], c)) / max(c, 0.01) * 100
        vol_ratio_5 = vols[i] / max(vol5[i], 1.0)

        # 位置分位（近30日）
        w_start = max(0, i - 29)
        w_low = min(lows[w_start : i + 1])
        w_high = max(highs[w_start : i + 1])
        pos_30 = (c - w_low) / max(w_high - w_low, 0.01)

        if i >= 5 and (c < ma10[i] * 0.992 and ma5[i] < ma10[i]):
            zone, label, color = "exit", "黄色·离场", "#F59E0B"
            reason = "跌破10日生命线且短期均线死叉，防守离场"
        elif i >= 10 and (rsi14[i] >= 74 or bias20 >= 11.5 or (pos_30 > 0.88 and upper_shadow > 2.2)):
            zone, label, color = "reduce", "紫色·减仓", "#8B5CF6"
            reason = "短线乖离偏大或高位滞涨上影，分批止盈减仓"
        elif i >= 5 and (ma5[i] >= ma10[i] and c >= ma5[i] * 0.995 and vol_ratio_5 >= 1.05 and pos_30 <= 0.82):
            zone, label, color = "buy", "红色·关注", "#E83838"
            reason = "均线多头共振且温和放量，位于低中位关注区"
        else:
            zone, label, color = "hold", "震荡·观察", "#94A3B8"
            reason = "均线粘合整理期，等待放量方向确认"

        signals.append(
            {
                "date": k["date"],
                "zone": zone,
                "label": label,
                "color": color,
                "ma5": ma5[i],
                "ma10": ma10[i],
                "ma20": ma20[i],
                "rsi": rsi14[i],
                "reason": reason,
            }
        )

    latest = signals[-1]
    return {
        "name": "十全十美",
        "slogan": "红色关注 · 紫色减仓 · 黄色离场 · 一目了然",
        "current_signal": latest,
        "series": signals,
        "guide": [
            {"color": "#E83838", "title": "红色关注区", "desc": "均线转强多头、量能温和放大且所处位置合理，代表具备短线关注与低吸条件。"},
            {"color": "#8B5CF6", "title": "紫色减仓区", "desc": "短线连续拉升后乖离偏大或出现高位放量滞涨，提示逢高分批锁利减仓。"},
            {"color": "#F59E0B", "title": "黄色离场区", "desc": "股价有效跌破短线支撑均线且趋势走弱，提示果断止损离场控制回撤。"},
        ],
    }
