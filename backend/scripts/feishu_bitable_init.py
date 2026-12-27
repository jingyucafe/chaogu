#!/usr/bin/env python3
"""鲸鱼智投 - 飞书多维表格（Bitable）一键自动建表脚本

作用：
你只需要先在 backend/.env 填好：
  - FEISHU_APP_ID
  - FEISHU_APP_SECRET
  - FEISHU_BITABLE_APP_TOKEN
然后执行：
  python3 backend/scripts/feishu_bitable_init.py

脚本会自动在你的飞书多维表格中创建两张标准表（全部字段名与类型与 feishu_sync.py 严格对齐）：
  1. 「鲸鱼每日尾盘选股」（15 列：交易日期、股票代码、股票名称、所属板块、入选状态、大盘择时、尾盘现价、当日涨幅%、换手率%、综合评分、机构共振金标、CYQ压力止盈位、建议止损价、盈亏比、风控备注）
  2. 「鲸鱼深度投研复盘」（6 列：日期、所属栏目、文章标题、30秒核心重点结论、发布时间、数据来源）

创建成功后，会在终端打印可直接复制到 backend/.env 的两行 TABLE_ID 配置！
支持 --dry-run 参数在不调用外部 API 的情况下预览表结构。
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.env_loader import load_local_env

load_local_env()

import httpx

FEISHU_API_BASE = "https://open.feishu.cn/open-apis"

# 飞书 Bitable 字段类型码：1=多行文本, 2=数字
PICKS_TABLE_SPEC: Dict[str, Any] = {
    "table": {
        "name": "鲸鱼每日尾盘选股",
        "default_view_name": "每日精选台账",
        "fields": [
            {"field_name": "股票名称", "type": 1},
            {"field_name": "交易日期", "type": 1},
            {"field_name": "股票代码", "type": 1},
            {"field_name": "所属板块", "type": 1},
            {"field_name": "入选状态", "type": 1},
            {"field_name": "大盘择时", "type": 1},
            {"field_name": "尾盘现价", "type": 2},
            {"field_name": "当日涨幅%", "type": 2},
            {"field_name": "换手率%", "type": 2},
            {"field_name": "综合评分", "type": 2},
            {"field_name": "机构共振金标", "type": 1},
            {"field_name": "CYQ压力止盈位", "type": 2},
            {"field_name": "建议止损价", "type": 2},
            {"field_name": "盈亏比", "type": 2},
            {"field_name": "风控备注", "type": 1},
        ],
    }
}

RESEARCH_TABLE_SPEC: Dict[str, Any] = {
    "table": {
        "name": "鲸鱼深度投研复盘",
        "default_view_name": "每日核心结论库",
        "fields": [
            {"field_name": "文章标题", "type": 1},
            {"field_name": "日期", "type": 1},
            {"field_name": "所属栏目", "type": 1},
            {"field_name": "30秒核心重点结论", "type": 1},
            {"field_name": "发布时间", "type": 1},
            {"field_name": "数据来源", "type": 1},
        ],
    }
}


def get_tenant_token(app_id: str, app_secret: str) -> str:
    with httpx.Client(timeout=12.0) as client:
        resp = client.post(
            f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal",
            json={"app_id": app_id, "app_secret": app_secret},
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"获取飞书 tenant_access_token 失败：{data.get('msg')} (code={data.get('code')})")
        return str(data["tenant_access_token"])


def list_existing_tables(token: str, app_token: str) -> Dict[str, str]:
    with httpx.Client(timeout=12.0) as client:
        resp = client.get(
            f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables",
            headers={"Authorization": f"Bearer {token}"},
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"读取多维表格列表失败：{data.get('msg')}（请确认已把自建应用添加到该多维表格的协作者/可编辑权限）")
        items: List[Dict[str, Any]] = (data.get("data") or {}).get("items") or []
        return {str(it.get("name")): str(it.get("table_id")) for it in items}


def create_table(token: str, app_token: str, spec: Dict[str, Any]) -> str:
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables",
            headers={"Authorization": f"Bearer {token}"},
            json=spec,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"创建数据表 [{spec['table']['name']}] 失败：{data.get('msg')}")
        return str((data.get("data") or {}).get("table_id") or "")


def main() -> None:
    parser = argparse.ArgumentParser(description="鲸鱼智投 - 飞书多维表格一键自动建表工具")
    parser.add_argument("--dry-run", action="store_true", help="仅打印建表结构，不调用飞书接口")
    args = parser.parse_args()

    if args.dry_run:
        print(json.dumps({"picks_table": PICKS_TABLE_SPEC, "research_table": RESEARCH_TABLE_SPEC}, ensure_ascii=False, indent=2))
        return

    app_id = os.environ.get("FEISHU_APP_ID", "").strip()
    app_secret = os.environ.get("FEISHU_APP_SECRET", "").strip()
    app_token = os.environ.get("FEISHU_BITABLE_APP_TOKEN", "").strip()

    missing = [k for k, v in [("FEISHU_APP_ID", app_id), ("FEISHU_APP_SECRET", app_secret), ("FEISHU_BITABLE_APP_TOKEN", app_token)] if not v]
    if missing:
        print(f"❌ 缺少必要环境变量：{', '.join(missing)}")
        print("请先复制 backend/.env.example 为 backend/.env 并填入以上三项，再重新运行本脚本。")
        sys.exit(1)

    print("1/3 正在向飞书开放平台换取 tenant_access_token ...")
    token = get_tenant_token(app_id, app_secret)
    print("2/3 正在检查多维表格中是否已存在目标数据表 ...")
    existing = list_existing_tables(token, app_token)

    picks_name = PICKS_TABLE_SPEC["table"]["name"]
    research_name = RESEARCH_TABLE_SPEC["table"]["name"]

    if picks_name in existing:
        picks_id = existing[picks_name]
        print(f"  ✓ 已存在 [{picks_name}] -> {picks_id}（直接复用）")
    else:
        picks_id = create_table(token, app_token, PICKS_TABLE_SPEC)
        print(f"  ✅ 已新建 [{picks_name}] -> {picks_id}")

    if research_name in existing:
        research_id = existing[research_name]
        print(f"  ✓ 已存在 [{research_name}] -> {research_id}（直接复用）")
    else:
        research_id = create_table(token, app_token, RESEARCH_TABLE_SPEC)
        print(f"  ✅ 已新建 [{research_name}] -> {research_id}")

    print("\n3/3 🎉 全部就绪！请把下面两行直接复制到你的 backend/.env 中：\n")
    print(f"FEISHU_PICKS_TABLE_ID={picks_id}")
    print(f"FEISHU_RESEARCH_TABLE_ID={research_id}")
    print("\n下一步可运行自检并测试推送：python3 backend/scripts/check_setup.py --test-feishu")


if __name__ == "__main__":
    main()
