"""首页聚合、全局搜索、实时快讯接口（接入真实行情与实时快讯缓存）"""

from fastapi import APIRouter, Query

from app.config import APP_NAME, APP_SLOGAN, DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.data.live_fetcher import shanghai_now
from app.data.provider import get_news, search_stocks
from app.database import get_daily_pick, load_strategy_config
from app.strategies.live_pipeline import scan_early_live, scan_short_live, scan_tail_live

router = APIRouter(prefix="/api", tags=["home"])


@router.get("/home")
def get_home_summary(refresh: bool = Query(False, description="是否强制拉取最新实时行情")):
    today = shanghai_now().strftime("%Y-%m-%d")
    saved = load_strategy_config("whale_admin", "tail")
    tail_params = TailStrategyParams(**saved) if saved else DEFAULT_TAIL_PARAMS

    # 若今日已有锁库快照且未要求强制刷新，直接读库；否则实时两阶段扫描
    tail_db = None if refresh else get_daily_pick(today, "tail")
    if tail_db:
        tail = tail_db
        data_source = tail_db["data_source"]
    else:
        tail = scan_tail_live(params=tail_params, save_snapshot=False, force_refresh=refresh)
        data_source = tail.get("data_source", "demo_snapshot")

    early_db = None if refresh else get_daily_pick(today, "early")
    early = early_db if early_db else scan_early_live(save_snapshot=False, force_refresh=False)

    short_db = None if refresh else get_daily_pick(today, "short")
    short = short_db if short_db else scan_short_live(save_snapshot=False, force_refresh=False)

    news_res = get_news("7x24", force_refresh=refresh)

    from app.data.trading_calendar import get_trading_session_status

    return {
        "brand": {"name": APP_NAME, "slogan": APP_SLOGAN},
        "data_source": data_source,
        "news_source": news_res.get("data_source", data_source),
        "trading_session": get_trading_session_status(),
        "updated_at": shanghai_now().strftime("%H:%M:%S"),
        "research_entries": [
            {"key": "morning", "title": "财经早读", "icon": "book"},
            {"key": "chief", "title": "首席观点", "icon": "chat"},
            {"key": "lhb", "title": "龙虎榜复盘", "icon": "trophy"},
        ],
        "quant_summary": {
            "tail": {
                "title": "尾盘量化选股",
                "subtitle": "尾盘进，早盘出",
                "win_rate": tail["win_rate"],
                "max_gain": tail["max_gain"],
                "count": len(tail["stocks"]),
            },
            "early": {
                "title": "早盘量化选股",
                "subtitle": "盘前选股，快人一步",
                "win_rate": early["win_rate"],
                "max_gain": early["max_gain"],
                "count": len(early["stocks"]),
            },
            "short": {
                "title": "短线强势股",
                "subtitle": "短线优选 · 快进快出 · 小资金最爱",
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
        "news_7x24": news_res.get("items", []),
    }


@router.get("/news")
def list_news(
    channel: str = Query("7x24", description="7x24 / 财经 / 公司 / 基金"),
    refresh: bool = Query(False, description="强制向实时源拉取最新快讯"),
):
    res = get_news(channel, force_refresh=refresh)
    return {
        "channel": channel,
        "data_source": res.get("data_source", "demo_snapshot"),
        "items": res.get("items", []),
    }


@router.get("/search")
def search(q: str = Query("", description="股票代码/名称/简拼/板块")):
    matched = search_stocks(q)
    return {
        "query": q,
        "items": [
            {
                "code": s["code"],
                "name": s["name"],
                "pinyin": s.get("pinyin", ""),
                "sector": s["sector"],
                "price": s["price"],
                "pct": s["pct"],
                "market_cap": s["market_cap"],
            }
            for s in matched
        ],
    }
