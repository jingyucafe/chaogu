"""鲸鱼智投 - 两阶段高速全市场实时选股扫描器 + 每日入库与次日战绩核算

为什么采用两阶段扫描：
- 沪深全市场有 5000+ 只股票，逐个拉 K 线既慢又容易触发限流；
- 第一阶段（<10ms）：在内存中用「海选 ①涨幅 ②量比换手 ③市值」瞬间把 5000 只缩圈到 15~45 只；
- 第二阶段（~1.5s）：并发只对这几十只拉取真实 60 日 K 线 + 真实 1 分钟分时曲线，执行「海选 ④均线放量 + 复选 4 维防坑」，最后落库 SQLite！
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

from app.config import DEFAULT_TAIL_PARAMS, TailStrategyParams
from app.data.live_fetcher import shanghai_now
from app.data.provider import get_live_spot_and_sectors, get_stock_with_kline_and_intraday
from app.database import get_previous_pick, record_job_run, save_daily_pick
from app.strategies.early_session import run_early_strategy
from app.strategies.risk_guard import evaluate_market_regime
from app.strategies.short_momentum import run_short_momentum_strategy
from app.strategies.tail_session import run_tail_strategy


def _enrich_candidates(candidates: List[Dict[str, Any]], max_fetch: int = 40) -> List[Dict[str, Any]]:
    """并发拉取候选股的真实 60 日 K 线与当日 1 分钟分时曲线"""
    targets = candidates[:max_fetch]
    enriched: List[Dict[str, Any]] = []

    if targets and all("klines" in s for s in targets):
        return targets

    with ThreadPoolExecutor(max_workers=6) as pool:
        future_map = {
            pool.submit(get_stock_with_kline_and_intraday, s["code"], s): s for s in targets
        }
        for fut in as_completed(future_map):
            try:
                item = fut.result()
                if item and item.get("klines") and len(item["klines"]) >= 20:
                    enriched.append(item)
            except Exception:
                continue
    return enriched


def _diversify_by_sector(stocks: List[Dict[str, Any]], max_per_sector: int = 2) -> List[Dict[str, Any]]:
    """行业正交分散（借鉴 AlphaSift）：防止精选股全押在同一个板块导致同涨同跌"""
    if len(stocks) <= 3:
        return stocks
    counts: Dict[str, int] = {}
    out: List[Dict[str, Any]] = []
    for s in stocks:
        sec = s.get("sector") or "其他"
        if counts.get(sec, 0) < max_per_sector:
            out.append(s)
            counts[sec] = counts.get(sec, 0) + 1
    return out


def scan_tail_live(
    params: TailStrategyParams = DEFAULT_TAIL_PARAMS,
    save_snapshot: bool = False,
    lock_snapshot: bool = False,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """执行全市场两阶段尾盘量化选股（含第0条大盘熔断 + 8条规则 + 30日公告排雷 + 行业分散）"""
    spot_res = get_live_spot_and_sectors(force_refresh=force_refresh)
    spot = spot_res["stocks"]
    sectors = spot_res.get("sectors") or {}
    source = spot_res["source"]

    # 第 0 条：大盘情绪择时熔断体检
    market_regime = evaluate_market_regime(spot, sectors)

    # 第一阶段：全市场内存海选 ①②③
    s1 = [s for s in spot if params.pct_min <= s["pct"] <= params.pct_max]
    s2 = [
        s
        for s in s1
        if s["volume_ratio"] >= params.volume_ratio_min
        and params.turnover_min <= s["turnover"] <= params.turnover_max
    ]
    s3 = [
        s
        for s in s2
        if params.market_cap_min <= s["market_cap"] <= params.market_cap_max
    ]
    s3.sort(key=lambda x: (-x.get("sector_pct", 0.0), -x["volume_ratio"]))

    # 第二阶段：仅对初筛通过的标的并发拉取真实 60 日 K 线、真实行业与分时
    enriched = _enrich_candidates(s3, max_fetch=40)

    stage1_counts = {"total": len(spot), "s1": len(s1), "s2": len(s2), "s3": len(s3)}
    result = run_tail_strategy(enriched, params=params, stage1_counts=stage1_counts)
    result["stocks"] = _diversify_by_sector(result["stocks"], max_per_sector=2)
    result["market_regime"] = market_regime
    result["data_source"] = source

    from app.config import select_adaptive_preset
    from app.data.trading_calendar import get_trading_session_status, latest_trading_day

    trade_date = latest_trading_day()
    result["trade_date"] = trade_date
    result["trading_session"] = get_trading_session_status()
    result["recommended_preset"] = select_adaptive_preset(market_regime["temperature"])

    prev = get_previous_pick("tail", trade_date)
    if prev and prev["stocks"]:
        sorted_prev = sorted(prev["stocks"], key=lambda x: -x.get("next_day_high", 0.0))[:3]
        result["yesterday_top"] = [
            {
                "rank": idx,
                "code": st["code"],
                "name": st["name"],
                "interval_gain": round(st.get("next_day_high", st.get("pct", 0.0)), 2),
            }
            for idx, st in enumerate(sorted_prev, start=1)
        ]

    if save_snapshot:
        save_daily_pick(
            trade_date=trade_date,
            strategy_key="tail",
            data_source=source,
            win_rate=result["win_rate"],
            max_gain=result["max_gain"],
            funnel=result["funnel"],
            stocks=result["stocks"],
            intercepted=result["intercepted"],
            params=params.model_dump(),
            is_locked=1 if lock_snapshot else 0,
        )
        record_job_run(
            job_name="tail_lock" if lock_snapshot else "tail_scan",
            status="ok",
            data_source=source,
            summary=f"[{market_regime['badge']}] 全市场{len(spot)}只 → 初筛{len(s3)}只 → 精选{len(result['stocks'])}只（拦截{len(result['intercepted'])}只）",
        )

    return result


def scan_early_live(
    save_snapshot: bool = False,
    lock_snapshot: bool = False,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """执行全市场早盘集合竞价量化选股（09:25 窗口）"""
    spot_res = get_live_spot_and_sectors(force_refresh=force_refresh)
    spot = spot_res["stocks"]
    source = spot_res["source"]

    cands = [
        s
        for s in spot
        if 1.0 <= s.get("early_gap", 0.0) <= 6.5
        and s.get("early_vol_ratio", s.get("volume_ratio", 0.0)) >= 1.5
        and s.get("sector_pct", 0.0) >= 0.0
    ]
    cands.sort(key=lambda x: (-x.get("early_vol_ratio", 0.0), -x.get("sector_pct", 0.0)))
    enriched = _enrich_candidates(cands, max_fetch=15)
    result = run_early_strategy(enriched if enriched else spot[:15])
    result["data_source"] = source
    trade_date = shanghai_now().strftime("%Y-%m-%d")
    result["trade_date"] = trade_date

    if save_snapshot:
        save_daily_pick(
            trade_date=trade_date,
            strategy_key="early",
            data_source=source,
            win_rate=result["win_rate"],
            max_gain=result["max_gain"],
            funnel=result["funnel"],
            stocks=result["stocks"],
            intercepted=result["intercepted"],
            is_locked=1 if lock_snapshot else 0,
        )
        record_job_run(
            job_name="early_lock" if lock_snapshot else "early_scan",
            status="ok",
            data_source=source,
            summary=f"全市场{len(spot)}只 → 竞价精选{len(result['stocks'])}只",
        )
    return result


def scan_short_live(
    save_snapshot: bool = False,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """执行短线强势股全市场扫描"""
    spot_res = get_live_spot_and_sectors(force_refresh=force_refresh)
    spot = spot_res["stocks"]
    source = spot_res["source"]

    cands = [
        s
        for s in spot
        if s["pct"] >= 4.0 and s["volume_ratio"] >= 1.4 and s.get("sector_pct", 0.0) >= -1.0
    ]
    cands.sort(key=lambda x: (-x["pct"], -x["amount"]))
    enriched = _enrich_candidates(cands, max_fetch=15)
    result = run_short_momentum_strategy(enriched if enriched else spot[:15])
    result["data_source"] = source
    trade_date = shanghai_now().strftime("%Y-%m-%d")
    result["trade_date"] = trade_date

    if save_snapshot:
        save_daily_pick(
            trade_date=trade_date,
            strategy_key="short",
            data_source=source,
            win_rate=result["win_rate"],
            max_gain=result["max_gain"],
            funnel=result["funnel"],
            stocks=result["stocks"],
            intercepted=result["intercepted"],
            is_locked=0,
        )
    return result


def evaluate_previous_day_performance(trade_date: Optional[str] = None) -> Dict[str, Any]:
    """盘后 15:15 自动核算上一个交易日入选股的真实「次日最高涨幅」「最新涨跌比」「最大涨跌幅」"""
    today = trade_date or shanghai_now().strftime("%Y-%m-%d")
    spot_res = get_live_spot_and_sectors(force_refresh=True)
    spot_map = {s["code"]: s for s in spot_res["stocks"]}
    source = spot_res["source"]

    updated_summary: Dict[str, Any] = {}
    for strategy_key in ("tail", "early", "short"):
        prev = get_previous_pick(strategy_key, today)
        if not prev or not prev["stocks"]:
            continue

        stocks = prev["stocks"]
        changed = False
        gains: List[float] = []
        for st in stocks:
            live = spot_map.get(st["code"])
            entry_price = float(st.get("price") or 0)
            if live and entry_price > 0:
                today_high = float(live.get("high") or live["price"])
                ndh = round((today_high - entry_price) / entry_price * 100, 2)
                st["next_day_high"] = ndh
                gains.append(ndh)
                changed = True
            elif st.get("next_day_high") is not None:
                gains.append(float(st["next_day_high"]))

        if changed and gains:
            win_rate = round(sum(1 for g in gains if g > 0) / len(gains) * 100, 2)
            max_gain = round(max(gains), 2)
            save_daily_pick(
                trade_date=prev["trade_date"],
                strategy_key=strategy_key,
                data_source=source,
                win_rate=win_rate,
                max_gain=max_gain,
                funnel=prev["funnel"],
                stocks=stocks,
                intercepted=prev["intercepted"],
                params=prev["params"],
                is_locked=1,
            )
            updated_summary[strategy_key] = {
                "evaluated_date": prev["trade_date"],
                "win_rate": win_rate,
                "max_gain": max_gain,
            }

    record_job_run(
        job_name="evaluate_next_day",
        status="ok",
        data_source=source,
        summary=f"核算完成：{updated_summary or '暂无待核算的前一日快照'}",
    )
    return updated_summary
