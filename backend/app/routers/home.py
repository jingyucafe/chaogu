"""首页聚合、全局搜索、实时快讯接口"""

from fastapi import APIRouter, Query

from app.config import APP_NAME, APP_SLOGAN
from app.data.provider import get_news, get_stock_universe, search_stocks
from app.strategies.early_session import run_early_strategy
from app.strategies.short_momentum import run_short_momentum_strategy
from app.strategies.tail_session import run_tail_strategy

router = APIRouter(prefix="/api", tags=["home"])


@router.get("/home")
def get_home_summary():
    data = get_stock_universe()
    universe = data["stocks"]
    tail = run_tail_strategy(universe)
    early = run_early_strategy(universe)
    short = run_short_momentum_strategy(universe)

    return {
        "brand": {"name": APP_NAME, "slogan": APP_SLOGAN},
        "data_source": data["source"],
        "research_entries": [
            {"key": "morning", "title": "财经早读", "icon": "book"},
            {"key": "chief", "title": "首席观点", "icon": "chat"},
            {"key": "lhb", "title": "龙虎榜复盘", "icon": "trophy"},
        ],
        "quant_summary": {
            "tail": {
                "title": tail["title"],
                "subtitle": tail["subtitle"],
                "win_rate": tail["win_rate"],
                "max_gain": tail["max_gain"],
                "count": len(tail["stocks"]),
            },
            "early": {
                "title": early["title"],
                "subtitle": early["subtitle"],
                "win_rate": early["win_rate"],
                "max_gain": early["max_gain"],
                "count": len(early["stocks"]),
            },
            "short": {
                "title": short["title"],
                "subtitle": short["subtitle"],
                "win_rate": short["win_rate"],
                "max_gain": short["max_gain"],
                "count": len(short["stocks"]),
            },
        },
        "indicators": [
            {
                "key": "shiquanshimei",
                "title": "十全十美",
                "subtitle": "红色关注 · 紫色减仓 · 黄色离场",
            },
            {
                "key": "qushiwang",
                "title": "趋势王",
                "subtitle": "主升擒龙 · 趋势为王",
            },
        ],
        "news_channels": ["7x24", "财经", "公司", "基金"],
        "news_7x24": get_news("7x24"),
    }


@router.get("/news")
def list_news(channel: str = Query("7x24", description="7x24 / 财经 / 公司 / 基金")):
    return {"channel": channel, "items": get_news(channel)}


@router.get("/search")
def search(q: str = Query("", description="股票代码/名称/简拼/板块")):
    matched = search_stocks(q)
    return {
        "query": q,
        "items": [
            {
                "code": s["code"],
                "name": s["name"],
                "pinyin": s["pinyin"],
                "sector": s["sector"],
                "price": s["price"],
                "pct": s["pct"],
                "market_cap": s["market_cap"],
            }
            for s in matched
        ],
    }
