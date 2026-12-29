#!/usr/bin/env python3
"""鲸鱼智投 v4.0 - 机构级飞书 4 表联动 + 全景卡片同步执行器

彻底修复：
1. 尾盘选股改调完整两阶段扫描 `scan_tail_live()`（新浪主源+Tushare Pro双源K线 + CYQ筹码 + 30日公告排雷 + 第0条情绪温度），杜绝选股归零；
2. 同步写入 4 张飞书多维表格：尾盘选股台账 + 深度投研全文库 + 龙虎榜席位穿透台账 + 全球资产与行业资金流看板；
3. 自动附带当日最新 5 条实时财经重点快讯。
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.env_loader import load_local_env

load_local_env()

from app.data.live_fetcher import (
    fetch_global_assets_board,
    fetch_lhb_and_ladder,
    fetch_live_news,
    fetch_sector_rankings,
)
from app.data.trading_calendar import is_a_share_trading_day, latest_trading_day
from app.database import init_db
from app.services import content_generator
from app.services.feishu_sync import sync_daily_to_feishu
from app.strategies.live_pipeline import scan_tail_live


def _safe_call(fn, default):
    try:
        return fn()
    except Exception:
        return default


def main() -> None:
    parser = argparse.ArgumentParser(description="鲸鱼智投 v4.0 机构级每日飞书同步执行器")
    parser.add_argument("--slot", choices=["morning", "tail", "close", "all"], default="all")
    parser.add_argument("--force", action="store_true", help="忽略休市日历强制执行")
    args = parser.parse_args()

    if not args.force and not is_a_share_trading_day():
        print("⏸ 今日为 A 股非交易日（周末或法定节假日），自动跳过推送。如需强制测试请加 --force。")
        return

    init_db()
    td = latest_trading_day()
    tail_res: Dict[str, Any] = {}
    articles: List[Dict[str, Any]] = []
    include_picks = False
    lhb_data: Optional[Dict[str, Any]] = None
    global_board: Dict[str, Dict[str, Any]] = _safe_call(fetch_global_assets_board, {})
    sectors: Dict[str, Dict[str, Any]] = _safe_call(fetch_sector_rankings, {})
    live_news: List[Dict[str, Any]] = _safe_call(lambda: fetch_live_news("7x24", page_size=8), [])
    card_title = f"🐳 鲸鱼智投机构级全景复盘与精选 ({td})"

    if args.slot == "morning":
        art = content_generator.generate_daily_morning_brief()
        articles = [{"column_key": "morning", "column_title": "财经早读", "article": art}]
        card_title = f"☀️ 鲸鱼智投 · 盘前财经早读、全球资产与公告排雷 ({td})"
    elif args.slot == "tail":
        tail_res = scan_tail_live(save_snapshot=True, lock_snapshot=False, force_refresh=True)
        include_picks = True
        card_title = f"🎯 鲸鱼智投 · 14:30 尾盘 8 条核心规则精选与CYQ止盈止损 ({td})"
    elif args.slot == "close":
        lhb_data = _safe_call(lambda: fetch_lhb_and_ladder(penetrate_seats=True), None)
        chief_art = content_generator.generate_daily_chief_insight()
        lhb_art = content_generator.generate_daily_lhb_review()
        articles = [
            {"column_key": "chief", "column_title": "首席观点", "article": chief_art},
            {"column_key": "lhb", "column_title": "龙虎榜席位穿透", "article": lhb_art},
        ]
        card_title = f"🏛 鲸鱼智投 · 盘后首席观点、龙虎榜席位穿透与资金流复盘 ({td})"
    else:  # all
        tail_res = scan_tail_live(save_snapshot=True, lock_snapshot=False, force_refresh=True)
        include_picks = True
        lhb_data = _safe_call(lambda: fetch_lhb_and_ladder(penetrate_seats=True), None)
        articles = [
            {"column_key": "morning", "column_title": "财经早读", "article": content_generator.generate_daily_morning_brief()},
            {"column_key": "chief", "column_title": "首席观点", "article": content_generator.generate_daily_chief_insight()},
            {"column_key": "lhb", "column_title": "龙虎榜席位穿透", "article": content_generator.generate_daily_lhb_review()},
        ]
        card_title = f"🐳 鲸鱼智投 · 机构级全量精选、龙虎榜穿透与三大深研 ({td})"

    res = sync_daily_to_feishu(
        tail_result=tail_res,
        articles=articles,
        trade_date=td,
        card_title=card_title,
        include_picks=include_picks,
        live_news=live_news,
        lhb_data=lhb_data,
        global_board=global_board,
        sectors=sectors,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))

    if res.get("dry_run"):
        print("\n⚠ 当前处于 dry_run 预演模式（未检测到飞书密钥）。")
    elif res.get("errors"):
        print(f"\n❌ 飞书同步存在错误：{res['errors']}", file=sys.stderr)
        sys.exit(1)
    else:
        print(
            f"\n✅ 飞书 v4.0 同步成功！slot={args.slot} webhook_sent={res['webhook_sent']} "
            f"picks={res['bitable_picks_written']} research={res['bitable_research_written']} "
            f"lhb={res['bitable_lhb_written']} macro={res['bitable_macro_written']}"
        )


if __name__ == "__main__":
    main()
