#!/usr/bin/env python3
"""鲸鱼智投 v3.1 - 一键全链路配置体检与实测脚本

用法：
  python3 backend/scripts/check_setup.py                # 检查所有配置、数据库、数据源与MCP
  python3 backend/scripts/check_setup.py --test-feishu  # 额外执行一次真实飞书同步测试
"""

import argparse
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.env_loader import load_local_env

loaded_env = load_local_env()


def main() -> None:
    parser = argparse.ArgumentParser(description="鲸鱼智投 v3.1 一键配置与连通性体检")
    parser.add_argument("--test-feishu", action="store_true", help="如果已配置飞书凭据，顺带发送一条真实同步测试")
    args = parser.parse_args()

    print("=" * 62)
    print("🐳 鲸鱼智投 v3.1 一键环境与生态配置体检")
    print("=" * 62)
    print(f"[.env 配置] {'✅ 已加载 ' + loaded_env if loaded_env else '⚠ 未检测到 backend/.env（可复制 backend/.env.example 为 backend/.env）'}")

    # 1. 安全与微信配置
    jwt_sec = os.environ.get("CHAOGU_JWT_SECRET", "")
    wx_appid = os.environ.get("WX_APPID", "").strip()
    wx_secret = os.environ.get("WX_SECRET", "").strip()
    print(f"[JWT 密钥]  {'✅ 已自定义生产密钥' if jwt_sec and 'change_me' not in jwt_sec and 'dev_secret' not in jwt_sec else '⚠ 当前为默认开发密钥（正式上线前建议修改 CHAOGU_JWT_SECRET）'}")
    print(f"[微信登录]  {'✅ 已配置 WX_APPID & WX_SECRET（正式微信 jscode2session 模式）' if (wx_appid and wx_secret) else '🟡 暂未配置（当前自动走安全开发态，不影响本地联调与个人使用）'}")

    # 2. 数据库与持仓表
    from app.database import init_db
    from app.services.broker_sync import init_broker_tables

    init_db()
    init_broker_tables()
    print("[SQLite库]  ✅ 核心表 + 外部券商持仓表初始化正常")

    # 3. 多源行情适配器
    from app.data.multi_source_adapter import get_multi_source_adapter

    adapter = get_multi_source_adapter()
    st = adapter.status()
    print(f"[主行情源]  ✅ 当前主数据源：{st.get('active_primary')}")
    for src in st.get("sources") or []:
        is_on = bool(src.get("enabled"))
        icon = "🟢" if is_on else "⚪"
        label = "已就绪" if is_on else "待配置"
        print(f"            {icon} {src.get('name')} ({src.get('id')}) -> {label} | {src.get('tier', '')}")

    # 4. 飞书同步配置
    wh = os.environ.get("WEBHOOK_FEISHU", "").strip()
    f_app = os.environ.get("FEISHU_APP_ID", "").strip()
    f_sec = os.environ.get("FEISHU_APP_SECRET", "").strip()
    f_bt = os.environ.get("FEISHU_BITABLE_APP_TOKEN", "").strip()
    f_pt = os.environ.get("FEISHU_PICKS_TABLE_ID", "").strip()
    f_rt = os.environ.get("FEISHU_RESEARCH_TABLE_ID", "").strip()

    print(f"[飞书卡片]  {'✅ 已配置群机器人 WEBHOOK_FEISHU' if wh else '⚪ 未配置（填 WEBHOOK_FEISHU 即可 1 分钟启用群推送）'}")
    if f_app and f_sec and f_bt and (f_pt or f_rt):
        print("[飞书表格]  ✅ 已完整配置多维表格 Bitable（自动写入选股台账与复盘库）")
    elif f_app and f_sec and f_bt:
        print("[飞书表格]  🟡 已填应用密钥与多维表格 Token，运行 `python3 backend/scripts/feishu_bitable_init.py` 即可自动建表并拿到 TABLE_ID")
    else:
        print("[飞书表格]  ⚪ 未配置（可选，配置后每日 14:36 & 17:36 自动写入结构化表格）")

    if args.test_feishu:
        print("\n--- 正在执行飞书同步测试 ---")
        from app.data.provider import get_live_spot_and_sectors
        from app.data.seed_data import RESEARCH_COLUMNS
        from app.database import list_db_research_articles
        from app.services.feishu_sync import sync_daily_to_feishu
        from app.strategies.tail_session import run_tail_strategy

        spot = get_live_spot_and_sectors(force_refresh=False)
        tail_res = run_tail_strategy(spot["stocks"])
        arts = []
        for k, title in [("morning", "财经早读"), ("chief", "首席观点"), ("lhb", "龙虎榜复盘")]:
            db_a = list_db_research_articles(k, limit=1)
            arts.append({"column_key": k, "column_title": title, "article": db_a[0] if db_a else RESEARCH_COLUMNS[k]["articles"][0]})
        res = sync_daily_to_feishu(tail_res, arts)
        print(f"测试结果：ok={res.get('ok')} dry_run={res.get('dry_run')} webhook_sent={res.get('webhook_sent')} picks_written={res.get('bitable_picks_written')} research_written={res.get('bitable_research_written')}")

    print("=" * 62)
    print("✅ 体检完成！下一步启动服务：cd backend && uvicorn app.main:app --reload --port 8000")


if __name__ == "__main__":
    main()
