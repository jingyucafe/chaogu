"""鲸鱼智投 - SQLite 持久化层

持久化内容：
1. users / watchlist / strategy_configs / feedbacks（多用户与自定义策略参数）
2. daily_picks（每日 09:25 / 14:30 / 15:00 锁定选股快照 + 15:15 真实次日最高涨幅核算）
3. research_articles（每日自动生成或管理员发布的财经早读 / 首席观点 / 龙虎榜复盘）
4. news_cache（7x24 / 财经 / 公司 / 基金实时快讯缓存）
5. job_runs（定时任务运行日志与数据源状态审计）
"""

import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

DB_PATH = os.environ.get(
    "CHAOGU_DB_PATH",
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "chaogu.sqlite3"),
)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            nickname TEXT NOT NULL,
            phone TEXT DEFAULT '',
            role TEXT DEFAULT 'member',
            unlocked INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS watchlist (
            user_id TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (user_id, code)
        );

        CREATE TABLE IF NOT EXISTS strategy_configs (
            user_id TEXT NOT NULL,
            strategy_key TEXT NOT NULL,
            params_json TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (user_id, strategy_key)
        );

        CREATE TABLE IF NOT EXISTS feedbacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            content TEXT NOT NULL,
            contact TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS daily_picks (
            trade_date TEXT NOT NULL,
            strategy_key TEXT NOT NULL,
            data_source TEXT NOT NULL,
            win_rate REAL NOT NULL,
            max_gain REAL NOT NULL,
            funnel_json TEXT NOT NULL,
            stocks_json TEXT NOT NULL,
            intercepted_json TEXT NOT NULL,
            params_json TEXT DEFAULT '{}',
            is_locked INTEGER DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (trade_date, strategy_key)
        );

        CREATE TABLE IF NOT EXISTS research_articles (
            article_id TEXT PRIMARY KEY,
            column_key TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            title TEXT NOT NULL,
            published_at TEXT NOT NULL,
            reads INTEGER DEFAULT 100,
            payload_json TEXT NOT NULL,
            data_source TEXT DEFAULT 'live',
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_research_col_date
            ON research_articles (column_key, trade_date DESC);

        CREATE TABLE IF NOT EXISTS news_cache (
            channel TEXT PRIMARY KEY,
            items_json TEXT NOT NULL,
            data_source TEXT NOT NULL,
            fetched_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS job_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_name TEXT NOT NULL,
            status TEXT NOT NULL,
            data_source TEXT NOT NULL,
            summary TEXT NOT NULL,
            ran_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS redeem_codes (
            code TEXT PRIMARY KEY,
            max_uses INTEGER DEFAULT 1,
            used_count INTEGER DEFAULT 0,
            note TEXT DEFAULT '',
            created_by TEXT DEFAULT 'whale_admin',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS paper_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            sector TEXT DEFAULT '',
            entry_price REAL NOT NULL,
            shares INTEGER DEFAULT 1000,
            stop_loss REAL NOT NULL,
            target_pressure REAL NOT NULL,
            status TEXT DEFAULT 'open',
            exit_price REAL DEFAULT 0.0,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            closed_at TEXT DEFAULT ''
        );
        """
    )
    cur.execute(
        """
        INSERT OR IGNORE INTO users (user_id, nickname, phone, role, unlocked, created_at)
        VALUES ('whale_admin', '鲸鱼策略师', '138****8888', 'admin', 1, ?)
        """,
        (datetime.now().isoformat(),),
    )
    # 预置一个演示 VIP 兑换码供测试体验
    cur.execute(
        """
        INSERT OR IGNORE INTO redeem_codes (code, max_uses, used_count, note, created_by, created_at)
        VALUES ('WHALE2026', 100, 0, '鲸鱼智投体验解锁码', 'whale_admin', ?)
        """,
        (datetime.now().isoformat(),),
    )
    conn.commit()
    conn.close()


# === 用户与自选股 ===
def upsert_user(
    user_id: str,
    nickname: str,
    phone: str = "",
    unlocked: int = 0,
    role: str = "member",
) -> Dict[str, Any]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if row:
        effective_role = "admin" if (row["role"] == "admin" or role == "admin") else "member"
        cur.execute(
            "UPDATE users SET nickname = ?, phone = ?, role = ?, unlocked = MAX(unlocked, ?) WHERE user_id = ?",
            (nickname, phone or row["phone"], effective_role, unlocked, user_id),
        )
    else:
        cur.execute(
            "INSERT INTO users (user_id, nickname, phone, role, unlocked, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, nickname, phone, role, unlocked, datetime.now().isoformat()),
        )
    conn.commit()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = dict(cur.fetchone())
    conn.close()
    return user


def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_watchlist(user_id: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT code, name, added_at FROM watchlist WHERE user_id = ? ORDER BY added_at DESC",
        (user_id,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def toggle_watchlist(user_id: str, code: str, name: str) -> Dict[str, Any]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM watchlist WHERE user_id = ? AND code = ?", (user_id, code))
    exists = cur.fetchone() is not None
    if exists:
        cur.execute("DELETE FROM watchlist WHERE user_id = ? AND code = ?", (user_id, code))
        in_watchlist = False
    else:
        cur.execute(
            "INSERT INTO watchlist (user_id, code, name, added_at) VALUES (?, ?, ?, ?)",
            (user_id, code, name, datetime.now().isoformat()),
        )
        in_watchlist = True
    conn.commit()
    conn.close()
    return {"code": code, "in_watchlist": in_watchlist}


def save_strategy_config(user_id: str, strategy_key: str, params: Dict[str, Any]) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO strategy_configs (user_id, strategy_key, params_json, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id, strategy_key)
        DO UPDATE SET params_json = excluded.params_json, updated_at = excluded.updated_at
        """,
        (user_id, strategy_key, json.dumps(params, ensure_ascii=False), datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def load_strategy_config(user_id: str, strategy_key: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT params_json FROM strategy_configs WHERE user_id = ? AND strategy_key = ?",
        (user_id, strategy_key),
    )
    row = cur.fetchone()
    conn.close()
    return json.loads(row["params_json"]) if row else None


def create_feedback(user_id: str, content: str, contact: str = "") -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO feedbacks (user_id, content, contact, created_at) VALUES (?, ?, ?, ?)",
        (user_id, content, contact, datetime.now().isoformat()),
    )
    fid = cur.lastrowid
    conn.commit()
    conn.close()
    return int(fid)


# === 每日选股快照与历史战绩 ===
def save_daily_pick(
    trade_date: str,
    strategy_key: str,
    data_source: str,
    win_rate: float,
    max_gain: float,
    funnel: List[Dict[str, Any]],
    stocks: List[Dict[str, Any]],
    intercepted: List[Dict[str, Any]],
    params: Optional[Dict[str, Any]] = None,
    is_locked: int = 0,
) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO daily_picks (
            trade_date, strategy_key, data_source, win_rate, max_gain,
            funnel_json, stocks_json, intercepted_json, params_json, is_locked, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(trade_date, strategy_key) DO UPDATE SET
            data_source = excluded.data_source,
            win_rate = excluded.win_rate,
            max_gain = excluded.max_gain,
            funnel_json = excluded.funnel_json,
            stocks_json = excluded.stocks_json,
            intercepted_json = excluded.intercepted_json,
            params_json = excluded.params_json,
            is_locked = MAX(daily_picks.is_locked, excluded.is_locked),
            updated_at = excluded.updated_at
        """,
        (
            trade_date,
            strategy_key,
            data_source,
            win_rate,
            max_gain,
            json.dumps(funnel, ensure_ascii=False),
            json.dumps(stocks, ensure_ascii=False),
            json.dumps(intercepted, ensure_ascii=False),
            json.dumps(params or {}, ensure_ascii=False),
            is_locked,
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def get_daily_pick(trade_date: str, strategy_key: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM daily_picks WHERE trade_date = ? AND strategy_key = ?",
        (trade_date, strategy_key),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "trade_date": row["trade_date"],
        "strategy_key": row["strategy_key"],
        "data_source": row["data_source"],
        "win_rate": row["win_rate"],
        "max_gain": row["max_gain"],
        "funnel": json.loads(row["funnel_json"]),
        "stocks": json.loads(row["stocks_json"]),
        "intercepted": json.loads(row["intercepted_json"]),
        "params": json.loads(row["params_json"]),
        "is_locked": bool(row["is_locked"]),
        "updated_at": row["updated_at"],
    }


def list_pick_dates(strategy_key: str, limit: int = 30) -> List[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT trade_date FROM daily_picks WHERE strategy_key = ? ORDER BY trade_date ASC LIMIT ?",
        (strategy_key, limit),
    )
    dates = [r["trade_date"] for r in cur.fetchall()]
    conn.close()
    return dates


def get_previous_pick(strategy_key: str, before_date: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT * FROM daily_picks
        WHERE strategy_key = ? AND trade_date < ?
        ORDER BY trade_date DESC LIMIT 1
        """,
        (strategy_key, before_date),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "trade_date": row["trade_date"],
        "strategy_key": row["strategy_key"],
        "data_source": row["data_source"],
        "win_rate": row["win_rate"],
        "max_gain": row["max_gain"],
        "funnel": json.loads(row["funnel_json"]),
        "stocks": json.loads(row["stocks_json"]),
        "intercepted": json.loads(row["intercepted_json"]),
        "params": json.loads(row["params_json"]),
        "is_locked": bool(row["is_locked"]),
        "updated_at": row["updated_at"],
    }


# === 投研文章持久化（自动生成 + 管理员发布）===
def save_research_article(
    article_id: str,
    column_key: str,
    trade_date: str,
    title: str,
    published_at: str,
    payload: Dict[str, Any],
    data_source: str = "live",
    reads: int = 128,
) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO research_articles (
            article_id, column_key, trade_date, title, published_at, reads, payload_json, data_source, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(article_id) DO UPDATE SET
            title = excluded.title,
            published_at = excluded.published_at,
            payload_json = excluded.payload_json,
            data_source = excluded.data_source
        """,
        (
            article_id,
            column_key,
            trade_date,
            title,
            published_at,
            reads,
            json.dumps(payload, ensure_ascii=False),
            data_source,
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def list_db_research_articles(column_key: str, limit: int = 20) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT article_id, column_key, trade_date, title, published_at, reads, payload_json, data_source
        FROM research_articles
        WHERE column_key = ?
        ORDER BY trade_date DESC, created_at DESC
        LIMIT ?
        """,
        (column_key, limit),
    )
    out: List[Dict[str, Any]] = []
    for r in cur.fetchall():
        payload = json.loads(r["payload_json"])
        payload.setdefault("id", r["article_id"])
        payload.setdefault("title", r["title"])
        payload.setdefault("published_at", r["published_at"])
        payload.setdefault("reads", r["reads"])
        payload["data_source"] = r["data_source"]
        out.append(payload)
    conn.close()
    return out


def get_db_research_article(article_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM research_articles WHERE article_id = ?", (article_id,))
    row = cur.fetchone()
    if row:
        cur.execute("UPDATE research_articles SET reads = reads + 1 WHERE article_id = ?", (article_id,))
        conn.commit()
    conn.close()
    if not row:
        return None
    payload = json.loads(row["payload_json"])
    payload.setdefault("id", row["article_id"])
    payload.setdefault("title", row["title"])
    payload.setdefault("published_at", row["published_at"])
    payload["reads"] = row["reads"] + 1
    payload["data_source"] = row["data_source"]
    return payload


# === 快讯缓存 ===
def save_news_cache(channel: str, items: List[Dict[str, Any]], data_source: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO news_cache (channel, items_json, data_source, fetched_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(channel) DO UPDATE SET
            items_json = excluded.items_json,
            data_source = excluded.data_source,
            fetched_at = excluded.fetched_at
        """,
        (channel, json.dumps(items, ensure_ascii=False), data_source, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def load_news_cache(channel: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM news_cache WHERE channel = ?", (channel,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "channel": row["channel"],
        "items": json.loads(row["items_json"]),
        "data_source": row["data_source"],
        "fetched_at": row["fetched_at"],
    }


# === 定时任务运行记录 ===
def record_job_run(job_name: str, status: str, data_source: str, summary: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO job_runs (job_name, status, data_source, summary, ran_at) VALUES (?, ?, ?, ?, ?)",
        (job_name, status, data_source, summary, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_recent_job_runs(limit: int = 12) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM job_runs ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# === 兑换码权益解锁 ===
def create_redeem_code(code: str, max_uses: int = 1, note: str = "", created_by: str = "whale_admin") -> Dict[str, Any]:
    clean = code.strip().upper()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO redeem_codes (code, max_uses, used_count, note, created_by, created_at)
        VALUES (?, ?, 0, ?, ?, ?)
        ON CONFLICT(code) DO UPDATE SET max_uses = excluded.max_uses, note = excluded.note
        """,
        (clean, max_uses, note, created_by, datetime.now().isoformat()),
    )
    conn.commit()
    cur.execute("SELECT * FROM redeem_codes WHERE code = ?", (clean,))
    row = dict(cur.fetchone())
    conn.close()
    return row


def redeem_unlock_code(user_id: str, code: str) -> Dict[str, Any]:
    clean = code.strip().upper()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM redeem_codes WHERE code = ?", (clean,))
    rc = cur.fetchone()
    if not rc:
        conn.close()
        return {"ok": False, "message": "无效的兑换码，请核对后重试"}
    if rc["used_count"] >= rc["max_uses"]:
        conn.close()
        return {"ok": False, "message": "该兑换码已达使用上限"}

    cur.execute("UPDATE redeem_codes SET used_count = used_count + 1 WHERE code = ?", (clean,))
    cur.execute("UPDATE users SET unlocked = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    u = cur.fetchone()
    conn.close()
    return {"ok": True, "message": "兑换成功！已永久解锁全部量化选股池", "user": dict(u) if u else None}


# === 模拟持仓与止盈止损跟踪 ===
def create_paper_position(
    user_id: str,
    code: str,
    name: str,
    sector: str,
    entry_price: float,
    shares: int,
    stop_loss: float,
    target_pressure: float,
    note: str = "",
) -> Dict[str, Any]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO paper_positions (
            user_id, code, name, sector, entry_price, shares, stop_loss, target_pressure, status, note, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?)
        """,
        (user_id, code, name, sector, entry_price, shares, stop_loss, target_pressure, note, datetime.now().isoformat()),
    )
    pid = cur.lastrowid
    conn.commit()
    cur.execute("SELECT * FROM paper_positions WHERE id = ?", (pid,))
    pos = dict(cur.fetchone())
    conn.close()
    return pos


def list_paper_positions(user_id: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM paper_positions WHERE user_id = ? ORDER BY status DESC, id DESC",
        (user_id,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def close_paper_position(user_id: str, position_id: int, exit_price: float) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM paper_positions WHERE id = ? AND user_id = ?",
        (position_id, user_id),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    cur.execute(
        "UPDATE paper_positions SET status = 'closed', exit_price = ?, closed_at = ? WHERE id = ?",
        (exit_price, datetime.now().isoformat(), position_id),
    )
    conn.commit()
    cur.execute("SELECT * FROM paper_positions WHERE id = ?", (position_id,))
    out = dict(cur.fetchone())
    conn.close()
    return out
