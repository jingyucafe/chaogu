"""鲸鱼智投 - 特色指标「趋势王」主升浪计算引擎

核心逻辑（主升擒龙 · 趋势为王）：
- 计算短期趋势线（EMA8）、中期生命线（EMA21）与自适应趋势通道上下轨；
- 识别主升启动信号（突破上轨/均线发散且斜率加速）、主升延续态与趋势破位警示；
- 输出趋势强度分（0~100），用于个股诊断与量化复选共振加分。
"""

from typing import Any, Dict, List


def _ema(values: List[float], span: int) -> List[float]:
    k = 2.0 / (span + 1)
    out: List[float] = []
    for i, v in enumerate(values):
        if i == 0:
            out.append(round(v, 3))
        else:
            out.append(round(v * k + out[-1] * (1 - k), 3))
    return out


def compute_qushiwang(klines: List[Dict[str, Any]]) -> Dict[str, Any]:
    closes = [k["close"] for k in klines]
    highs = [k["high"] for k in klines]
    lows = [k["low"] for k in klines]

    fast = _ema(closes, 8)
    slow = _ema(closes, 21)

    series: List[Dict[str, Any]] = []
    for i, k in enumerate(klines):
        # 简易 ATR 估算趋势通道宽度
        start = max(0, i - 13)
        tr_avg = sum((highs[j] - lows[j]) for j in range(start, i + 1)) / (i - start + 1)
        upper = round(slow[i] + tr_avg * 1.6, 2)
        lower = round(slow[i] - tr_avg * 1.2, 2)

        slope = ((fast[i] - fast[max(0, i - 3)]) / max(fast[max(0, i - 3)], 0.01)) * 100
        spread = ((fast[i] - slow[i]) / max(slow[i], 0.01)) * 100

        if fast[i] > slow[i] and closes[i] >= fast[i] and slope > 1.2:
            stage = "main_wave"
            label = "主升擒龙"
            color = "#E83838"
            score = min(98, int(72 + slope * 4 + spread * 3))
        elif fast[i] > slow[i] and closes[i] >= slow[i]:
            stage = "uptrend"
            label = "多头蓄势"
            color = "#F97316"
            score = min(82, int(60 + spread * 4))
        elif closes[i] < lower or (fast[i] < slow[i] and slope < -1.0):
            stage = "downtrend"
            label = "趋势走弱"
            color = "#10B981"
            score = max(18, int(42 + slope * 5))
        else:
            stage = "sideways"
            label = "箱体震荡"
            color = "#64748B"
            score = 50

        series.append(
            {
                "date": k["date"],
                "fast": fast[i],
                "slow": slow[i],
                "upper": upper,
                "lower": lower,
                "stage": stage,
                "label": label,
                "color": color,
                "score": max(10, min(99, score)),
            }
        )

    latest = series[-1]
    return {
        "name": "趋势王",
        "slogan": "主升擒龙 · 趋势为王",
        "current_trend": latest,
        "series": series,
        "guide": [
            {"color": "#E83838", "title": "主升擒龙", "desc": "快线强势上穿并远离慢线，股价沿通道上轨加速推进，适合顺势持股与回踩快线跟踪。"},
            {"color": "#F97316", "title": "多头蓄势", "desc": "处于多头结构但尚未加速，关注放量突破上轨时的主升启动点。"},
            {"color": "#10B981", "title": "趋势走弱", "desc": "快慢线死叉或跌破通道下轨，控制仓位切忌逆势抄底。"},
        ],
    }
