"""鲸鱼智投 2.0 - 真正的 CYQ 历史换手衰减筹码分布算法（参考 InStock / 通达信原理）

算法原理：
1. 将历史价格区间 [min_low, max_high] 均匀划分为 N=60 个价位桶（bins）；
2. 从最早交易日逐日向前推进：
   - 已有筹码按当日换手率 r 衰减：chip[p] *= (1 - r)
   - 当日新增换手筹码 r 按三角分布（均值落在均价/收盘价附近）注入当日 [low, high] 区间；
3. 计算实战核心指标：
   - profit_ratio：当前价下方获利盘比例(%)
   - avg_cost：市场平均持仓成本价
   - concentration_90：90% 筹码集中度（越小代表筹码越集中、锁仓越好）
   - main_peak_price：筹码主峰价位
   - upper_pressure：当前价上方最大的套牢筹码峰压力位
   - lower_support：当前价下方最大的支撑筹码峰价位
   - histogram：供 K 线图右侧直接绘制筹码峰的归一化柱状数据
"""

from typing import Any, Dict, List


def compute_cyq_distribution(
    klines: List[Dict[str, Any]],
    latest_turnover_pct: float = 6.0,
    num_bins: int = 50,
) -> Dict[str, Any]:
    if not klines:
        return {
            "profit_ratio": 50.0,
            "avg_cost": 0.0,
            "concentration_90": 20.0,
            "main_peak_price": 0.0,
            "upper_pressure": 0.0,
            "lower_support": 0.0,
            "histogram": [],
        }

    min_p = min(k["low"] for k in klines) * 0.985
    max_p = max(k["high"] for k in klines) * 1.015
    if max_p <= min_p:
        max_p = min_p + 1.0

    step = (max_p - min_p) / num_bins
    prices = [min_p + (i + 0.5) * step for i in range(num_bins)]
    chips = [0.0] * num_bins

    vols = [max(float(k.get("volume", 1)), 1.0) for k in klines]
    avg_vol = sum(vols) / len(vols)
    base_turn = max(0.015, min(0.18, (latest_turnover_pct or 5.0) / 100.0))

    for idx, k in enumerate(klines):
        # 估算当日真实换手率（用当日量相对均量比例缩放）
        rel_vol = vols[idx] / max(avg_vol, 1.0)
        turn = max(0.008, min(0.35, base_turn * rel_vol))
        if idx == 0:
            turn = 1.0

        # 旧筹码按换手衰减
        decay = 1.0 - turn
        for i in range(num_bins):
            chips[i] *= decay

        # 当日新筹码按三角分布铺在 [low, high]，顶点在当日成交重心
        lo, hi = k["low"], k["high"]
        center = (k["open"] + k["close"] * 2 + hi + lo) / 5.0
        weights = [0.0] * num_bins
        w_sum = 0.0
        for i, p in enumerate(prices):
            if lo - step * 0.5 <= p <= hi + step * 0.5:
                span = max(hi - lo, step)
                dist = abs(p - center) / span
                w = max(0.1, 1.0 - dist)
                weights[i] = w
                w_sum += w
        if w_sum <= 0:
            nearest = min(range(num_bins), key=lambda i: abs(prices[i] - center))
            weights[nearest] = 1.0
            w_sum = 1.0

        for i in range(num_bins):
            if weights[i] > 0:
                chips[i] += turn * (weights[i] / w_sum)

    total_chip = sum(chips) or 1.0
    norm = [c / total_chip for c in chips]
    cur_price = klines[-1]["close"]

    # 获利盘比例 & 平均成本
    profit_ratio = round(sum(norm[i] for i in range(num_bins) if prices[i] <= cur_price) * 100, 1)
    avg_cost = round(sum(norm[i] * prices[i] for i in range(num_bins)), 2)

    # 90% 筹码集中度（5%分位 ~ 95%分位）
    cum = 0.0
    p05, p95 = prices[0], prices[-1]
    for i, c in enumerate(norm):
        cum += c
        if cum >= 0.05 and p05 == prices[0]:
            p05 = prices[i]
        if cum >= 0.95:
            p95 = prices[i]
            break
    concentration_90 = round((p95 - p05) / max(p95 + p05, 0.01) * 100, 1)

    # 主峰、上方套牢筹码峰压力位、下方支撑筹码峰
    main_idx = max(range(num_bins), key=lambda i: norm[i])
    main_peak_price = round(prices[main_idx], 2)

    upper_indices = [i for i in range(num_bins) if prices[i] >= cur_price * 1.045 and norm[i] > 0.008]
    if upper_indices:
        up_peak = max(upper_indices, key=lambda i: norm[i])
        upper_pressure = round(max(prices[up_peak], cur_price * 1.07), 2)
    else:
        # 上方无明显套牢盘（解放区/突破形态），按 12% 空间测算
        upper_pressure = round(cur_price * 1.12, 2)

    lower_indices = [i for i in range(num_bins) if prices[i] <= cur_price * 0.985 and norm[i] > 0.008]
    if lower_indices:
        lo_peak = max(lower_indices, key=lambda i: norm[i])
        lower_support = round(prices[lo_peak], 2)
    else:
        lower_support = round(cur_price * 0.95, 2)

    # 压缩为 24 档直方图便于前端 Canvas / Web 渲染
    max_c = max(norm) or 1.0
    bucket_size = max(1, num_bins // 24)
    histogram: List[Dict[str, Any]] = []
    for i in range(0, num_bins, bucket_size):
        seg_c = sum(norm[i : i + bucket_size])
        seg_p = sum(prices[i : i + bucket_size]) / max(len(prices[i : i + bucket_size]), 1)
        histogram.append(
            {
                "price": round(seg_p, 2),
                "weight": round(seg_c / max_c, 3),
                "is_profit": seg_p <= cur_price,
            }
        )

    return {
        "profit_ratio": profit_ratio,
        "avg_cost": avg_cost,
        "concentration_90": concentration_90,
        "main_peak_price": main_peak_price,
        "upper_pressure": upper_pressure,
        "lower_support": lower_support,
        "is_locked_chips": concentration_90 <= 16.0 and profit_ratio >= 65.0,
        "histogram": histogram,
    }
