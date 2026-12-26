"""鲸鱼智投 3.0 - A 股真实交易日历（内置 2026~2027 法定节假日休市表 + 防脏数据保护）

作用：
1. 调度器在春节、国庆、五一、清明、端午、中秋、元旦等工作日休市自动静默跳过；
2. 非交易日自动将快照日期锚定到「最近一个真实交易日」，杜绝休市重复写入污染历史战绩账本。
"""

from datetime import date, datetime, timedelta
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

SH_TZ = ZoneInfo("Asia/Shanghai")

# A 股 2026 & 2027 法定节假日休市日期集合（不含普通周末，周末由 weekday()>=5 自动判定）
CN_HOLIDAYS = {
    # 2026 年
    "2026-01-01", "2026-01-02",  # 元旦
    "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20", "2026-02-23",  # 春节
    "2026-04-06",  # 清明
    "2026-05-01", "2026-05-04", "2026-05-05",  # 劳动节
    "2026-06-19",  # 端午
    "2026-09-25",  # 中秋
    "2026-10-01", "2026-10-02", "2026-10-05", "2026-10-06", "2026-10-07",  # 国庆
    # 2027 年
    "2027-01-01",  # 元旦
    "2027-02-05", "2027-02-08", "2027-02-09", "2027-02-10", "2027-02-11", "2027-02-12",  # 春节
    "2027-04-05",  # 清明
    "2027-05-03", "2027-05-04", "2027-05-05",  # 劳动节
    "2027-06-09",  # 端午
    "2027-09-15",  # 中秋
    "2027-10-01", "2027-10-04", "2027-10-05", "2027-10-06", "2027-10-07",  # 国庆
}


def shanghai_today() -> date:
    return datetime.now(SH_TZ).date()


def is_a_share_trading_day(d: Optional[date] = None) -> bool:
    target = d or shanghai_today()
    if target.weekday() >= 5:
        return False
    return target.strftime("%Y-%m-%d") not in CN_HOLIDAYS


def latest_trading_day(d: Optional[date] = None) -> str:
    """若当日休市，自动向前追溯最近一个真实 A 股交易日（YYYY-MM-DD）"""
    cur = d or shanghai_today()
    for _ in range(15):
        if is_a_share_trading_day(cur):
            return cur.strftime("%Y-%m-%d")
        cur -= timedelta(days=1)
    return cur.strftime("%Y-%m-%d")


def get_trading_session_status() -> Dict[str, Any]:
    now = datetime.now(SH_TZ)
    today = now.date()
    trading = is_a_share_trading_day(today)
    anchor_date = latest_trading_day(today)
    hhmm = now.strftime("%H:%M")

    if not trading:
        reason = "法定节假日休市" if today.strftime("%Y-%m-%d") in CN_HOLIDAYS else "周末休市"
        phase = "closed_holiday"
        label = f"{reason} · 数据锚定最近交易日 {anchor_date}"
    elif hhmm < "09:15":
        phase = "pre_market"
        label = f"盘前准备期（{anchor_date} 09:25 锁定早盘股池）"
    elif "09:15" <= hhmm <= "09:25":
        phase = "call_auction"
        label = "集合竞价中 · 09:25 锁定早盘选股"
    elif "09:30" <= hhmm <= "11:30" or "13:00" <= hhmm < "14:30":
        phase = "intraday"
        label = "A 股盘中实时交易中"
    elif "14:30" <= hhmm <= "15:00":
        phase = "tail_window"
        label = "🎯 尾盘黄金选股窗口（14:30~15:00）"
    else:
        phase = "after_close"
        label = f"已收盘 · {anchor_date} 盘后复盘与战绩核算期"

    return {
        "is_trading_day": trading,
        "today": today.strftime("%Y-%m-%d"),
        "anchor_trade_date": anchor_date,
        "phase": phase,
        "label": label,
    }
