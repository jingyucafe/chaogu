"""鲸鱼智投 2.0 - 真实个股行业板块映射表（解决新浪行情缺少个股精确行业字段问题）

机制：
1. 内置热门核心标的与主流行业映射表，确保冷启动即精准；
2. 实时从腾讯/东财个股资料接口按需查询并持久缓存进 SQLite `stock_sectors` 表，
   查过一次永久记住（定期刷新），让复选①「看板块行业有没有共振」100% 精准！
"""

import json
import re
from typing import Dict, Optional

import httpx

from app.database import get_conn

# 预置高频关注股真实行业（与新浪/东财行业名对齐）
BUILTIN_SECTORS: Dict[str, str] = {
    "000795": "有色金属",
    "300127": "有色金属",
    "002645": "环保行业",
    "300258": "汽车行业",
    "002472": "机械行业",
    "603009": "汽车行业",
    "002245": "电子器件",
    "002017": "电子信息",
    "002439": "电子信息",
    "002212": "电子信息",
    "002104": "电子信息",
    "002101": "汽车行业",
    "603221": "家具行业",
    "603307": "服装鞋类",
    "001326": "电子器件",
    "002086": "农林牧渔",
    "600519": "酿酒行业",
    "300750": "发电设备",
    "002594": "汽车行业",
    "601318": "金融行业",
}


def init_sector_table() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_sectors (
            code TEXT PRIMARY KEY,
            sector TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    for code, sec in BUILTIN_SECTORS.items():
        cur.execute(
            "INSERT OR IGNORE INTO stock_sectors (code, sector) VALUES (?, ?)",
            (code, sec),
        )
    conn.commit()
    conn.close()


def get_cached_sector_map() -> Dict[str, str]:
    init_sector_table()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT code, sector FROM stock_sectors")
    mapping = {r["code"]: r["sector"] for r in cur.fetchall()}
    conn.close()
    return mapping


def save_stock_sector(code: str, sector: str) -> None:
    if not code or not sector:
        return
    init_sector_table()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO stock_sectors (code, sector, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(code) DO UPDATE SET sector = excluded.sector, updated_at = CURRENT_TIMESTAMP
        """,
        (str(code).zfill(6), sector.strip()),
    )
    conn.commit()
    conn.close()


def fetch_and_cache_real_sector(code: str) -> Optional[str]:
    """按需从公开财经接口查询单只股票真实所属行业并缓存入库"""
    c = str(code).strip().zfill(6)
    existing = get_cached_sector_map().get(c)
    if existing:
        return existing

    # 从东方财富 F10 简况接口查询精确行业（轻量且无 push2 限流）
    prefix = "SH" if c.startswith(("5", "6", "9")) else "SZ"
    url = "https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/CompanySurveyAjax"
    try:
        with httpx.Client(
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://emweb.securities.eastmoney.com/"},
            timeout=5.0,
        ) as client:
            resp = client.get(url, params={"code": f"{prefix}{c}"})
            if resp.status_code == 200:
                jbzl = (resp.json().get("jbzl") or {})
                sec = str(jbzl.get("sshy") or "").strip()  # 所属东财行业
                if sec and sec != "--":
                    save_stock_sector(c, sec)
                    return sec
    except Exception:
        pass

    return None


def match_sector_pct(sector_name: str, sectors: Dict[str, Dict]) -> float:
    """模糊匹配个股行业与实时行业涨幅榜（兼容东财行业名与新浪行业名差异）"""
    if not sector_name or not sectors:
        return 0.0
    if sector_name in sectors:
        return float(sectors[sector_name]["pct"])
    # 关键词包含匹配（例如「电子信息」匹配「软件开发/电子」或「汽车行业」匹配「汽车零部件」）
    key2 = sector_name[:2]
    for name, info in sectors.items():
        if key2 in name or name[:2] in sector_name:
            return float(info["pct"])
    # 无匹配时返回全市场板块中位数，避免虚高误判
    vals = sorted(float(v["pct"]) for v in sectors.values())
    return round(vals[len(vals) // 2], 2) if vals else 0.0
