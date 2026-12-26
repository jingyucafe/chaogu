"""鲸鱼智投 - 统一行情数据适配器（实时抓取 + SQLite 缓存 + 自动无感降级演示数据）"""

import os
import time
from typing import Any, Dict, List, Optional

from app.data import live_fetcher
from app.data.seed_data import NEWS_FEED, RESEARCH_COLUMNS, build_seed_universe
from app.database import (
    get_db_research_article,
    list_db_research_articles,
    load_news_cache,
    save_news_cache,
)

# 默认开启实时模式（环境变量 DISABLE_LIVE_FETCH=1 可强制纯离线演示）
LIVE_ENABLED = os.environ.get("DISABLE_LIVE_FETCH", "0") != "1"

_SPOT_CACHE: Dict[str, Any] = {"stocks": None, "sectors": {}, "fetched_at": 0.0, "source": "demo_snapshot"}
_KLINE_CACHE: Dict[str, Dict[str, Any]] = {}
_SPOT_TTL_SEC = 120
_KLINE_TTL_SEC = 300


def get_live_spot_and_sectors(force_refresh: bool = False) -> Dict[str, Any]:
    """获取全市场实时快照与行业板块排行；网络受限时自动回退内置演示股池"""
    now = time.time()
    if (
        not force_refresh
        and _SPOT_CACHE["stocks"] is not None
        and (now - _SPOT_CACHE["fetched_at"]) < _SPOT_TTL_SEC
    ):
        return {
            "stocks": _SPOT_CACHE["stocks"],
            "sectors": _SPOT_CACHE["sectors"],
            "source": _SPOT_CACHE["source"],
            "fetched_at": _SPOT_CACHE["fetched_at"],
        }

    if LIVE_ENABLED:
        try:
            spot = live_fetcher.fetch_a_share_spot()
            if len(spot) >= 100:
                try:
                    sectors = live_fetcher.fetch_sector_rankings()
                except Exception:
                    sectors = {}

                # 按板块统计当日涨停家数（>=9.8% 或 创业板/科创板 >=19.8%）
                limit_up_by_sector: Dict[str, int] = {}
                for s in spot:
                    is_20 = s["code"].startswith(("300", "301", "688"))
                    if s["pct"] >= (19.6 if is_20 else 9.7):
                        sec = s["sector"]
                        limit_up_by_sector[sec] = limit_up_by_sector.get(sec, 0) + 1

                from app.data.sector_map import get_cached_sector_map, match_sector_pct

                cached_sec_map = get_cached_sector_map()
                for s in spot:
                    if s["sector"] in ("", "A股热点", "综合行业") and s["code"] in cached_sec_map:
                        s["sector"] = cached_sec_map[s["code"]]
                    s["sector_pct"] = match_sector_pct(s["sector"], sectors)
                    s["sector_limit_up"] = limit_up_by_sector.get(s["sector"], 0)

                _SPOT_CACHE.update(
                    {
                        "stocks": spot,
                        "sectors": sectors,
                        "fetched_at": now,
                        "source": "eastmoney_live",
                    }
                )
                return {
                    "stocks": spot,
                    "sectors": sectors,
                    "source": "eastmoney_live",
                    "fetched_at": now,
                }
        except Exception:
            pass

    # 降级：高保真演示股池
    seed = build_seed_universe()
    _SPOT_CACHE.update({"stocks": seed, "sectors": {}, "fetched_at": now, "source": "demo_snapshot"})
    return {"stocks": seed, "sectors": {}, "source": "demo_snapshot", "fetched_at": now}


def get_stock_universe(force_refresh: bool = False) -> Dict[str, Any]:
    res = get_live_spot_and_sectors(force_refresh=force_refresh)
    return {"stocks": res["stocks"], "source": res["source"], "sectors": res["sectors"]}


def get_stock_with_kline_and_intraday(code: str, spot_hint: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """获取单只股票完整数据（行情 + 真实行业板块 + 真实60日K线 + 真实分时曲线 + 精确量比），带短期缓存"""
    from app.data.sector_map import fetch_and_cache_real_sector, match_sector_pct

    c = str(code).strip().zfill(6)
    now = time.time()
    cached = _KLINE_CACHE.get(c)
    if cached and (now - cached["fetched_at"]) < _KLINE_TTL_SEC:
        return cached["stock"]

    spot_all = get_live_spot_and_sectors()
    sectors = spot_all.get("sectors") or {}
    base = dict(spot_hint) if spot_hint else None
    if base is None:
        for s in spot_all["stocks"]:
            if s["code"] == c:
                base = dict(s)
                break

    if LIVE_ENABLED:
        try:
            from app.data.kline_cache import get_or_fetch_klines

            klines = get_or_fetch_klines(c, live_fetcher.fetch_stock_kline, limit=65)
            if len(klines) >= 22:
                intraday = live_fetcher.fetch_stock_intraday(c)
                rq = intraday.get("real_quote") or {}
                real_sec = fetch_and_cache_real_sector(c)
                if base is None:
                    last_k = klines[-1]
                    sec_name = real_sec or "A股"
                    base = {
                        "code": c,
                        "name": rq.get("name") or c,
                        "pinyin": "",
                        "sector": sec_name,
                        "sector_pct": match_sector_pct(sec_name, sectors) if sectors else 1.2,
                        "sector_limit_up": 1,
                        "price": rq.get("price") or last_k["close"],
                        "pct": rq.get("pct") if rq.get("pct") is not None else last_k["pct"],
                        "volume_ratio": intraday.get("real_vol_ratio") or 1.2,
                        "turnover": rq.get("turnover") or 5.0,
                        "market_cap": rq.get("market_cap") or 100.0,
                        "amount": last_k["amount"],
                        "next_day_high": 0.0,
                    }
                else:
                    if intraday.get("real_vol_ratio", 0) > 0:
                        base["volume_ratio"] = intraday["real_vol_ratio"]
                    if rq.get("name"):
                        base["name"] = rq["name"]
                    if real_sec:
                        base["sector"] = real_sec
                        if sectors:
                            base["sector_pct"] = match_sector_pct(real_sec, sectors)
                base["klines"] = klines
                base["intraday"] = intraday
                base["data_source"] = "eastmoney_live"
                _KLINE_CACHE[c] = {"stock": base, "fetched_at": now}
                return base
        except Exception:
            pass

    # 若实时拉取失败，尝试演示池
    if base and "klines" in base:
        base["data_source"] = "demo_snapshot"
        return base
    for s in build_seed_universe():
        if s["code"] == c:
            s["data_source"] = "demo_snapshot"
            return s
    return None


def get_stock_by_code(code: str) -> Optional[Dict[str, Any]]:
    return get_stock_with_kline_and_intraday(code)


def search_stocks(query: str) -> List[Dict[str, Any]]:
    q = query.strip().upper()
    stocks = get_live_spot_and_sectors()["stocks"]
    if not q:
        return stocks[:12]
    matched = [
        s
        for s in stocks
        if q in s["code"].upper()
        or q in s["name"].upper()
        or q in s.get("pinyin", "").upper()
        or q in s.get("sector", "").upper()
    ]
    return matched[:20]


def refresh_news_channel(channel: str = "7x24") -> Dict[str, Any]:
    """主动拉取实时快讯并写入 SQLite 缓存"""
    if LIVE_ENABLED:
        try:
            items = live_fetcher.fetch_live_news(channel)
            if items:
                save_news_cache(channel, items, "eastmoney_live")
                return {"channel": channel, "items": items, "data_source": "eastmoney_live"}
        except Exception:
            pass

    fallback = NEWS_FEED.get(channel, NEWS_FEED["7x24"])
    save_news_cache(channel, fallback, "demo_snapshot")
    return {"channel": channel, "items": fallback, "data_source": "demo_snapshot"}


def get_news(channel: str = "7x24", force_refresh: bool = False) -> Dict[str, Any]:
    """获取快讯（优先读 3 分钟内 SQLite 缓存，否则实时抓取，失败兜底演示数据）"""
    if not force_refresh:
        cached = load_news_cache(channel)
        if cached and cached["items"]:
            return cached
    return refresh_news_channel(channel)


def get_research_column(column_key: str) -> Optional[Dict[str, Any]]:
    """合并 SQLite 中每日实时生成/发布的投研文章与内置归档文章"""
    base = RESEARCH_COLUMNS.get(column_key)
    if not base:
        return None
    db_articles = list_db_research_articles(column_key)
    seen_ids = {a["id"] for a in db_articles}
    merged = list(db_articles) + [a for a in base["articles"] if a["id"] not in seen_ids]
    out = dict(base)
    out["articles"] = merged
    return out


def get_research_article_by_id(column_key: str, article_id: str) -> Optional[Dict[str, Any]]:
    db_art = get_db_research_article(article_id)
    if db_art:
        return db_art
    col = RESEARCH_COLUMNS.get(column_key)
    if not col:
        return None
    for a in col["articles"]:
        if a["id"] == article_id:
            return a
    return None
