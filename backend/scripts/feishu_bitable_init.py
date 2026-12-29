#!/usr/bin/env python3
"""鲸鱼智投 v4.0 - 飞书多维表格（4表联动机构级工作台）一键自动建表/无损升级脚本

自动在你的飞书多维表格中创建并维护 4 张联动专业数据表：
  1. 「鲸鱼每日尾盘选股」（15 列：精选股 + 拦截股 + CYQ止盈止损 + 机构共振金标）
  2. 「鲸鱼深度投研复盘」（7 列：30秒重点结论 + 新增「完整深度正文」长文本列）
  3. 「龙虎榜席位穿透台账」（10 列：买五/卖五营业部 + 机构净买 + 游资标签 + 拉萨预警）
  4. 「全球资产与行业资金流看板」（7 列：8大全球资产 + 7大A股核心指数 + 领涨/领跌行业Top10）

支持幂等重跑：已存在的表自动复用，并自动补齐缺失的新字段（如「完整深度正文」）。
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
        "default_view_name": "机构级全文库",
        "fields": [
            {"field_name": "文章标题", "type": 1},
            {"field_name": "日期", "type": 1},
            {"field_name": "所属栏目", "type": 1},
            {"field_name": "30秒核心重点结论", "type": 1},
            {"field_name": "完整深度正文", "type": 1},
            {"field_name": "发布时间", "type": 1},
            {"field_name": "数据来源", "type": 1},
        ],
    }
}

LHB_TABLE_SPEC: Dict[str, Any] = {
    "table": {
        "name": "龙虎榜席位穿透台账",
        "default_view_name": "机构与游资席位穿透",
        "fields": [
            {"field_name": "股票名称", "type": 1},
            {"field_name": "交易日期", "type": 1},
            {"field_name": "股票代码", "type": 1},
            {"field_name": "所属板块", "type": 1},
            {"field_name": "涨跌幅%", "type": 2},
            {"field_name": "龙虎榜净买", "type": 1},
            {"field_name": "机构净买(万)", "type": 2},
            {"field_name": "席位定性与游资标签", "type": 1},
            {"field_name": "买方核心席位", "type": 1},
            {"field_name": "卖方核心席位", "type": 1},
            {"field_name": "上榜原因", "type": 1},
        ],
    }
}

MACRO_TABLE_SPEC: Dict[str, Any] = {
    "table": {
        "name": "全球资产与行业资金流看板",
        "default_view_name": "每日全景复盘看板",
        "fields": [
            {"field_name": "名称", "type": 1},
            {"field_name": "交易日期", "type": 1},
            {"field_name": "资产分类", "type": 1},
            {"field_name": "最新价/点位", "type": 2},
            {"field_name": "涨跌幅%", "type": 2},
            {"field_name": "核心备注/领涨股", "type": 1},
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


def _extract_raw_token(val: str) -> tuple:
    s = (val or "").strip()
    is_wiki = "/wiki/" in s
    for marker in ("/base/", "/wiki/"):
        if marker in s:
            s = s.split(marker, 1)[1]
            break
    s = s.split("?", 1)[0].split("#", 1)[0].strip("/")
    return s, is_wiki


def resolve_bitable_app_token(token: str, raw_input: str) -> str:
    raw_tok, is_wiki = _extract_raw_token(raw_input)
    with httpx.Client(timeout=12.0) as client:
        if not is_wiki:
            r0 = client.get(
                f"{FEISHU_API_BASE}/bitable/v1/apps/{raw_tok}/tables",
                headers={"Authorization": f"Bearer {token}"},
            )
            if r0.status_code == 200 and r0.json().get("code") == 0:
                return raw_tok

        rw = client.get(
            f"{FEISHU_API_BASE}/wiki/v2/spaces/get_node",
            params={"token": raw_tok},
            headers={"Authorization": f"Bearer {token}"},
        )
        if rw.status_code == 200:
            wd = rw.json()
            if wd.get("code") == 0:
                node = (wd.get("data") or {}).get("node") or {}
                if node.get("obj_type") == "bitable" and node.get("obj_token"):
                    print(f"  ℹ 检测到知识库多维表格，已自动解析底层 app_token: {node['obj_token']}")
                    return str(node["obj_token"])
            elif is_wiki:
                raise RuntimeError(f"检测到知识库(/wiki/)表格，自动解析失败：{wd.get('msg')}")
    return raw_tok


def list_existing_tables(token: str, app_token: str) -> Dict[str, str]:
    with httpx.Client(timeout=12.0) as client:
        resp = client.get(
            f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables",
            headers={"Authorization": f"Bearer {token}"},
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"读取多维表格列表失败：{data.get('msg')}")
        items: List[Dict[str, Any]] = (data.get("data") or {}).get("items") or []
        return {str(it.get("name")): str(it.get("table_id")) for it in items}


def ensure_fields(token: str, app_token: str, table_id: str, fields: List[Dict[str, Any]]) -> None:
    """无损补齐已有数据表缺失的新字段（例如给旧复盘表补加「完整深度正文」）"""
    with httpx.Client(timeout=12.0, headers={"Authorization": f"Bearer {token}"}) as client:
        r = client.get(f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/fields")
        if r.status_code != 200 or r.json().get("code") != 0:
            return
        existing_names = {str(it.get("field_name")) for it in ((r.json().get("data") or {}).get("items") or [])}
        for f in fields:
            fname = f["field_name"]
            if fname not in existing_names:
                rc = client.post(
                    f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/fields",
                    json={"field_name": fname, "type": f["type"]},
                )
                if rc.status_code == 200 and rc.json().get("code") == 0:
                    print(f"    + 已自动补齐新字段 [{fname}]")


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
    parser = argparse.ArgumentParser(description="鲸鱼智投 v4.0 - 飞书多维表格 4 表一键自动建表/升级工具")
    parser.add_argument("--dry-run", action="store_true", help="仅打印 4 表结构，不调用飞书接口")
    args = parser.parse_args()

    all_specs = [
        ("FEISHU_PICKS_TABLE_ID", PICKS_TABLE_SPEC),
        ("FEISHU_RESEARCH_TABLE_ID", RESEARCH_TABLE_SPEC),
        ("FEISHU_LHB_TABLE_ID", LHB_TABLE_SPEC),
        ("FEISHU_MACRO_TABLE_ID", MACRO_TABLE_SPEC),
    ]

    if args.dry_run:
        print(json.dumps({k: v for k, v in all_specs}, ensure_ascii=False, indent=2))
        return

    app_id = os.environ.get("FEISHU_APP_ID", "").strip()
    app_secret = os.environ.get("FEISHU_APP_SECRET", "").strip()
    app_token = os.environ.get("FEISHU_BITABLE_APP_TOKEN", "").strip()

    missing = [k for k, v in [("FEISHU_APP_ID", app_id), ("FEISHU_APP_SECRET", app_secret), ("FEISHU_BITABLE_APP_TOKEN", app_token)] if not v]
    if missing:
        print(f"❌ 缺少必要环境变量：{', '.join(missing)}")
        sys.exit(1)

    print("1/3 正在向飞书开放平台换取 tenant_access_token ...")
    token = get_tenant_token(app_id, app_secret)
    app_token = resolve_bitable_app_token(token, app_token)
    print("2/3 正在检查并初始化 4 张联动数据表 ...")
    existing = list_existing_tables(token, app_token)

    outputs: Dict[str, str] = {}
    for env_key, spec in all_specs:
        tname = spec["table"]["name"]
        if tname in existing:
            tid = existing[tname]
            print(f"  ✓ 已存在 [{tname}] -> {tid}（检查并补齐缺失字段）")
            ensure_fields(token, app_token, tid, spec["table"]["fields"])
        else:
            tid = create_table(token, app_token, spec)
            print(f"  ✅ 已新建 [{tname}] -> {tid}")
        outputs[env_key] = tid

    print("\n3/3 🎉 4 张专业数据表全部就绪！配置如下：\n")
    for k, v in outputs.items():
        print(f"{k}={v}")


if __name__ == "__main__":
    main()
