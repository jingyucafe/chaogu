#!/usr/bin/env python3
"""鲸鱼智投 - 云端全自动每日飞书同步执行器（供 GitHub Actions / 服务器 Cron 调用）

支持 4 个时段模式：
  - morning : 北京时间 08:20 — 隔夜全球 8 大资产 + 盘前公告淘金/避雷 + 财经早读核心结论
  - tail    : 北京时间 14:36 — 尾盘 8 条核心规则 + 第 0 条情绪熔断 + CYQ 止盈止损精选
  - close   : 北京时间 17:36 — 首席观点 + 龙虎榜买卖前五席位穿透复盘
  - all     : 一次执行全部（最适合手动首次测试验证）

内置 A 股 2026~2027 交易日历校验：周末与法定节假日休市自动静默跳过（加 --force 可强制测试）。
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.env_loader import load_local_env

load_local_env()

from app.data.provider import get_live_spot_and_sectors
from app.data.trading_calendar import is_a_share_trading_day, latest_trading_day
from app.database import init_db
from app.services import content_generator
from app.services.feishu_sync import sync_daily_to_feishu
from app.strategies.tail_session import run_tail_strategy


def main() -> None:
    parser = argparse.ArgumentParser(description="鲸鱼智投每日定时飞书同步执行器")
    parser.add_argument("--slot", choices=["morning", "tail", "close", "all"], default="all")
    parser.add_argument("--force", action="store_true", help="忽略休市日历，强制执行（用于周末或手动测试）")
    args = parser.parse_args()

    if not args.force and not is_a_share_trading_day():
        print("⏸ 今日为 A 股非交易日（周末或法定节假日），自动跳过推送。如需强制测试请加 --force。")
        return

    init_db()
    td = latest_trading_day()
    tail_res: Dict[str, Any] = {}
    articles: List[Dict[str, Any]] = []
    include_picks = False
    card_title = f"🐳 鲸鱼智投每日选股与深度复盘 ({td})"

    if args.slot == "morning":
        art = content_generator.generate_daily_morning_brief()
        articles = [{"column_key": "morning", "column_title": "财经早读", "article": art}]
        card_title = f"☀️ 鲸鱼智投 · 盘前财经早读与公告排雷 ({td})"
    elif args.slot == "tail":
        spot = get_live_spot_and_sectors(force_refresh=True)
        tail_res = run_tail_strategy(spot["stocks"])
        include_picks = True
        card_title = f"🎯 鲸鱼智投 · 14:36 尾盘 8 条规则精选 ({td})"
    elif args.slot == "close":
        chief_art = content_generator.generate_daily_chief_insight()
        lhb_art = content_generator.generate_daily_lhb_review()
        articles = [
            {"column_key": "chief", "column_title": "首席观点", "article": chief_art},
            {"column_key": "lhb", "column_title": "龙虎榜席位穿透", "article": lhb_art},
        ]
        card_title = f"🏛 鲸鱼智投 · 盘后首席观点与龙虎榜穿透 ({td})"
    else:  # all
        spot = get_live_spot_and_sectors(force_refresh=True)
        tail_res = run_tail_strategy(spot["stocks"])
        include_picks = True
        articles = [
            {"column_key": "morning", "column_title": "财经早读", "article": content_generator.generate_daily_morning_brief()},
            {"column_key": "chief", "column_title": "首席观点", "article": content_generator.generate_daily_chief_insight()},
            {"column_key": "lhb", "column_title": "龙虎榜席位穿透", "article": content_generator.generate_daily_lhb_review()},
        ]
        card_title = f"🐳 鲸鱼智投 · 每日精选与三大深度投研全报 ({td})"

    live_news: List[Dict[str, Any]] = []
    try:
        from app.data.live_fetcher import fetch_live_news
        live_news = fetch_live_news("7x24", page_size=8) or []
    except Exception:
        live_news = []

    res = sync_daily_to_feishu(
        tail_result=tail_res,
        articles=articles,
        trade_date=td,
        card_title=card_title,
        include_picks=include_picks,
        live_news=live_news,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))

    if res.get("dry_run"):
        print("\n⚠ 当前处于 dry_run 预演模式（未检测到 WEBHOOK_FEISHU 或 Bitable 密钥）。请在 GitHub Secrets 或 backend/.env 填入密钥。")
    elif res.get("errors"):
        print(f"\n❌ 飞书同步存在错误：{res['errors']}", file=sys.stderr)
        sys.exit(1)
    else:
        print(f"\n✅ 飞书同步成功！slot={args.slot} webhook_sent={res['webhook_sent']} picks={res['bitable_picks_written']} research={res['bitable_research_written']}")


if __name__ == "__main__":
    main()
