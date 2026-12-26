"""鲸鱼智投 3.0 - SQLite K 线增量持久化缓存 + Singleflight 并发请求合并锁

作用：
1. 多个用户同一时间打开同一只股票诊股时，只向外部行情源发 1 次请求（Singleflight 锁防并发雪崩与封 IP）；
2. 已拉取过的历史日 K 线持久落盘 SQLite，若最新日期已对齐最近交易日则直接 5ms 读库返回，不再重复拉 65 根！
"""

import threading
from typing import Any, Callable, Dict, List

from app.data.trading_calendar import latest_trading_day
from app.database import get_conn

_LOCK_GUARD = threading.Lock()
_STOCK_LOCKS: Dict[str, threading.Lock] = {}


def _lock_for(code: str) -> threading.Lock:
    with _LOCK_GUARD:
        lk = _STOCK_LOCKS.get(code)
        if lk is None:
            lk = threading.Lock()
            _STOCK_LOCKS[code] = lk
        return lk


def init_kline_cache_table() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS kline_daily_cache (
            code TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            open REAL NOT NULL,
            close REAL NOT NULL,
            high REAL NOT NULL,
            low REAL NOT NULL,
            volume INTEGER NOT NULL,
            amount REAL NOT NULL,
            pct REAL NOT NULL,
            PRIMARY KEY (code, trade_date)
        )
        """
    )
    conn.commit()
    conn.close()


def _load_cached_klines(code: str, limit: int = 65) -> List[Dict[str, Any]]:
    init_kline_cache_table()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT trade_date, open, close, high, low, volume, amount, pct
        FROM kline_daily_cache
        WHERE code = ?
        ORDER BY trade_date DESC
        LIMIT ?
        """,
        (code, limit),
    )
    rows = [
        {
            "date": r["trade_date"],
            "open": r["open"],
            "close": r["close"],
            "high": r["high"],
            "low": r["low"],
            "volume": r["volume"],
            "amount": r["amount"],
            "pct": r["pct"],
        }
        for r in cur.fetchall()
    ]
    conn.close()
    rows.reverse()
    return rows


def _save_klines(code: str, klines: List[Dict[str, Any]]) -> None:
    if not klines:
        return
    init_kline_cache_table()
    conn = get_conn()
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO kline_daily_cache (code, trade_date, open, close, high, low, volume, amount, pct)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(code, trade_date) DO UPDATE SET
            open = excluded.open,
            close = excluded.close,
            high = excluded.high,
            low = excluded.low,
            volume = excluded.volume,
            amount = excluded.amount,
            pct = excluded.pct
        """,
        [
            (
                code,
                k["date"],
                float(k["open"]),
                float(k["close"]),
                float(k["high"]),
                float(k["low"]),
                int(k["volume"]),
                float(k.get("amount", 0.0)),
                float(k.get("pct", 0.0)),
            )
            for k in klines
        ],
    )
    conn.commit()
    conn.close()


def get_or_fetch_klines(
    code: str,
    fetcher_fn: Callable[[str, int], List[Dict[str, Any]]],
    limit: int = 65,
    force_refresh: bool = False,
) -> List[Dict[str, Any]]:
    """增量缓存读取：若 SQLite 已有最新交易日数据则秒级返回，否则仅合并发 1 次增量拉取"""
    c = str(code).strip().zfill(6)
    anchor = latest_trading_day()

    with _lock_for(c):
        cached = _load_cached_klines(c, limit=limit)
        if not force_refresh and len(cached) >= 25 and cached[-1]["date"] >= anchor:
            return cached

        # 增量优化：若已有历史底库只差最近几天，仅拉最近 10 根补齐；否则全量拉 65 根
        fetch_lim = 10 if (len(cached) >= 45 and not force_refresh) else limit
        fresh = fetcher_fn(c, fetch_lim)
        if fresh:
            _save_klines(c, fresh)
            return _load_cached_klines(c, limit=limit)
        return cached
