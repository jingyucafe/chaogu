"""鲸鱼智投 - SQLite 轻量持久化层（用户、解锁权益、自选股、自定义策略参数、建议反馈）"""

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
        """
    )
    # 预置默认管理员账号（方便演示与策略调优）
    cur.execute(
        """
        INSERT OR IGNORE INTO users (user_id, nickname, phone, role, unlocked, created_at)
        VALUES ('whale_admin', '鲸鱼策略师', '138****8888', 'admin', 1, ?)
        """,
        (datetime.now().isoformat(),),
    )
    conn.commit()
    conn.close()


def upsert_user(user_id: str, nickname: str, phone: str = "", unlocked: int = 1) -> Dict[str, Any]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE users SET nickname = ?, phone = ?, unlocked = MAX(unlocked, ?) WHERE user_id = ?",
            (nickname, phone or row["phone"], unlocked, user_id),
        )
    else:
        cur.execute(
            "INSERT INTO users (user_id, nickname, phone, role, unlocked, created_at) VALUES (?, ?, ?, 'member', ?, ?)",
            (user_id, nickname, phone, unlocked, datetime.now().isoformat()),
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
