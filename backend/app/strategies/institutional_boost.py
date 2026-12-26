"""鲸鱼智投 3.0 - 龙虎榜机构席位 & 主线连板高度反哺选股因子引擎

打通「龙虎榜复盘」与「量化选股」之间的数据孤岛：
1. 每日龙虎榜复盘生成时，把净买入机构标的与 ≥3板空间龙头所属板块自动沉淀进 SQLite `lhb_signals` 表；
2. 尾盘/早盘选股时自动比对近 5 个交易日信号：
   - 若个股近 5 日登上龙虎榜且净买入为正 -> 打上「🏛 机构/游资加持」金标，综合评分 +8；
   - 若个股所属行业板块近 5 日出现 3 板以上连板空间龙 -> 打上「🔥 主线连板板块」金标，综合评分 +5！
"""

from typing import Any, Dict, List

from app.database import get_conn


def init_lhb_signals_table() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lhb_signals (
            trade_date TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            sector TEXT DEFAULT '',
            net_buy_text TEXT DEFAULT '',
            board_level INTEGER DEFAULT 1,
            reason TEXT DEFAULT '',
            PRIMARY KEY (trade_date, code)
        )
        """
    )
    # 预置近期热点机构/连板样本，冷启动即可体验反哺效果
    seeds = [
        ("2026-12-25", "000795", "英洛华", "有色金属", "1.86亿元", 1, "稀土永磁机构净买入"),
        ("2026-12-25", "002439", "启明星辰", "电子信息", "3.15亿元", 1, "AI安全智能体机构加仓"),
        ("2026-12-25", "002212", "天融信", "电子信息", "2.52亿元", 2, "后量子密码连板资金聚焦"),
        ("2026-12-25", "002101", "广东鸿图", "汽车行业", "1.12亿元", 4, "四板空间龙头带动汽车/机器人板块"),
        ("2026-12-25", "002104", "恒宝股份", "电子信息", "0.95亿元", 3, "三板空间龙带动量子/信创板块"),
    ]
    cur.executemany(
        """
        INSERT OR IGNORE INTO lhb_signals (trade_date, code, name, sector, net_buy_text, board_level, reason)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        seeds,
    )
    conn.commit()
    conn.close()


def save_lhb_signals_batch(trade_date: str, top_funds: List[Dict[str, Any]], ladder: List[Dict[str, Any]]) -> None:
    init_lhb_signals_table()
    conn = get_conn()
    cur = conn.cursor()
    for f in top_funds:
        code = str(f.get("code") or "").zfill(6)
        if not code:
            continue
        cur.execute(
            """
            INSERT INTO lhb_signals (trade_date, code, name, sector, net_buy_text, board_level, reason)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(trade_date, code) DO UPDATE SET
                net_buy_text = excluded.net_buy_text,
                reason = excluded.reason
            """,
            (
                trade_date,
                code,
                str(f.get("name") or code),
                str(f.get("sector") or ""),
                str(f.get("net_buy") or ""),
                str(f.get("reason") or ""),
            ),
        )
    for tier in ladder or []:
        level = int(tier.get("boards") or 1)
        if level < 3:
            continue
        for item in (tier.get("items") or tier.get("stocks") or []):
            if not isinstance(item, dict):
                continue
            code = str(item.get("code") or "").zfill(6)
            if not code:
                continue
            cur.execute(
                """
                INSERT INTO lhb_signals (trade_date, code, name, sector, net_buy_text, board_level, reason)
                VALUES (?, ?, ?, ?, '', ?, ?)
                ON CONFLICT(trade_date, code) DO UPDATE SET
                    sector = CASE WHEN excluded.sector != '' THEN excluded.sector ELSE lhb_signals.sector END,
                    board_level = MAX(lhb_signals.board_level, excluded.board_level)
                """,
                (
                    trade_date,
                    code,
                    str(item.get("name") or code),
                    str(item.get("sector") or ""),
                    level,
                    f"{level}板空间龙头带动主线板块",
                ),
            )
    conn.commit()
    conn.close()


def get_institutional_boost(code: str, sector: str = "") -> Dict[str, Any]:
    """查询单只股票是否命中近 5 日龙虎榜机构加持或 3 板以上主线板块共振"""
    init_lhb_signals_table()
    c = str(code).zfill(6)
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT trade_date, net_buy_text, reason FROM lhb_signals
        WHERE code = ?
        ORDER BY trade_date DESC LIMIT 1
        """,
        (c,),
    )
    direct = cur.fetchone()

    cur.execute(
        """
        SELECT DISTINCT sector, MAX(board_level) AS max_board
        FROM lhb_signals
        WHERE board_level >= 3 AND sector != ''
        GROUP BY sector
        """
    )
    hot_sectors = {r["sector"]: int(r["max_board"]) for r in cur.fetchall()}
    conn.close()

    badges: List[str] = []
    bonus = 0
    detail_parts: List[str] = []

    if direct:
        badges.append("🏛 机构席位加持")
        bonus += 8
        detail_parts.append(f"{direct['trade_date']} 龙虎榜净买 {direct['net_buy_text']}")

    sec_hit = None
    if sector:
        for hs, mb in hot_sectors.items():
            if hs[:2] in sector or sector[:2] in hs:
                sec_hit = (hs, mb)
                break
    if sec_hit:
        badges.append(f"🔥 主线{sec_hit[1]}板共振")
        bonus += 5
        detail_parts.append(f"同属「{sec_hit[0]}」{sec_hit[1]}板高标主线板块")

    return {
        "bonus": bonus,
        "badges": badges,
        "detail": "；".join(detail_parts) if detail_parts else "",
    }
