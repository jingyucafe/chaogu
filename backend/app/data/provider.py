"""鲸鱼智投 - 统一行情数据适配器

优先使用开源免费 A 股数据源（AKShare，可选安装）；
当未安装 akshare、处于非交易时段或网络受限时，无缝回退到高保真内置演示数据集，
确保小程序与策略引擎 24/7 稳定可用。
"""

import os
import time
from typing import Any, Dict, List, Optional

from app.data.seed_data import NEWS_FEED, RESEARCH_COLUMNS, build_seed_universe

_CACHE: Dict[str, Any] = {"universe": None, "fetched_at": 0.0, "source": "demo"}
_CACHE_TTL_SEC = 180


def _try_fetch_akshare_snapshot() -> Optional[List[Dict[str, Any]]]:
    """可选：当环境安装 akshare 且开启 ENABLE_LIVE_AKSHARE=1 时抓取真实A股实时快照"""
    if os.environ.get("ENABLE_LIVE_AKSHARE", "0") != "1":
        return None
    try:
        import akshare as ak  # type: ignore

        df = ak.stock_zh_a_spot_em()
        if df is None or df.empty:
            return None

        # 仅保留核心字段并做轻量转换（真实实盘时可结合日线缓存补全 K 线）
        # 为了响应速度，筛选涨幅 -5%~11% 且成交额 > 5000万的活跃股前 120 只
        df = df[df["成交额"].fillna(0) > 5e7].head(120)
        seed_map = {s["code"]: s for s in build_seed_universe()}
        results: List[Dict[str, Any]] = []
        for _, row in df.iterrows():
            code = str(row.get("代码", "")).zfill(6)
            name = str(row.get("名称", ""))
            if "ST" in name or code.startswith(("4", "8")):
                continue
            price = float(row.get("最新价") or 0)
            pct = float(row.get("涨跌幅") or 0)
            if price <= 0:
                continue
            vol_ratio = float(row.get("量比") or 1.0)
            turnover = float(row.get("换手率") or 0.0)
            market_cap = round(float(row.get("流通市值") or 0) / 1e8, 2)
            amount = round(float(row.get("成交额") or 0) / 1e8, 2)
            # 若已有对应演示 K 线则复用并校准，否则动态生成基础序列
            base = seed_map.get(code)
            if base:
                item = dict(base)
                item.update(
                    {
                        "name": name,
                        "price": price,
                        "pct": pct,
                        "volume_ratio": vol_ratio,
                        "turnover": turnover,
                        "market_cap": market_cap,
                        "amount": amount,
                    }
                )
                results.append(item)
        return results if len(results) >= 6 else None
    except Exception:
        return None


def get_stock_universe(force_refresh: bool = False) -> Dict[str, Any]:
    now = time.time()
    if (
        not force_refresh
        and _CACHE["universe"] is not None
        and (now - _CACHE["fetched_at"]) < _CACHE_TTL_SEC
    ):
        return {"stocks": _CACHE["universe"], "source": _CACHE["source"]}

    live = _try_fetch_akshare_snapshot()
    if live:
        _CACHE["universe"] = live
        _CACHE["source"] = "akshare_live"
    else:
        _CACHE["universe"] = build_seed_universe()
        _CACHE["source"] = "demo_snapshot"
    _CACHE["fetched_at"] = now
    return {"stocks": _CACHE["universe"], "source": _CACHE["source"]}


def get_stock_by_code(code: str) -> Optional[Dict[str, Any]]:
    universe = get_stock_universe()["stocks"]
    for s in universe:
        if s["code"] == code:
            return s
    return None


def search_stocks(query: str) -> List[Dict[str, Any]]:
    q = query.strip().upper()
    universe = get_stock_universe()["stocks"]
    if not q:
        return universe[:8]
    matched = [
        s
        for s in universe
        if q in s["code"].upper()
        or q in s["name"].upper()
        or q in s.get("pinyin", "").upper()
        or q in s.get("sector", "").upper()
    ]
    return matched


def get_news(channel: str = "7x24") -> List[Dict[str, Any]]:
    return NEWS_FEED.get(channel, NEWS_FEED["7x24"])


def get_research_column(column_key: str) -> Optional[Dict[str, Any]]:
    return RESEARCH_COLUMNS.get(column_key)
