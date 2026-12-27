#!/usr/bin/env python3
"""鲸鱼智投 - 本地实盘券商 QMT / miniQMT 持仓自动同步桥接脚本（合规只读持仓上报）

使用场景：
国内 A 股实盘券商受监管限制不开放公网 API。
当你向支持迅投 QMT/miniQMT 的券商（如国金、国信、银河、华鑫等）申请开通 miniQMT 后：
1. 在你的 Windows 电脑打开 miniQMT 极简模式；
2. 运行本脚本，每 30 秒只读查询本地真实股票持仓，并加密同步到「鲸鱼智投」云端后端；
3. 小程序和飞书立刻自动为你的真实持仓绑定 CYQ 筹码止盈线 + 止损线实时盯盘预警！

运行示例：
  # 实盘 miniQMT 模式（Windows + 已安装 xtquant）：
  python qmt_bridge_client.py --api https://你的域名 --token 你的JWT --qmt-path "D:/国金QMT/userdata_mini" --account 88888888

  # 零依赖演练测试模式（任意电脑可直接测试整条同步链路）：
  python qmt_bridge_client.py --api http://127.0.0.1:8000 --token 你的JWT --demo --once
"""

import argparse
import sys
import time
from typing import Any, Dict, List

import httpx


def read_positions_from_miniqmt(qmt_path: str, account_id: str) -> List[Dict[str, Any]]:
    """通过券商官方 xtquant.xttrader 只读拉取本地实盘持仓"""
    try:
        from xtquant.xttrader import XtQuantTrader
        from xtquant.xttype import StockAccount
    except ImportError as exc:
        raise RuntimeError("未检测到 xtquant 库，请在安装券商 miniQMT 的 Windows Python 环境中运行，或加 --demo 测试") from exc

    session_id = int(time.time()) % 1000000
    trader = XtQuantTrader(qmt_path, session_id)
    trader.start()
    if trader.connect() != 0:
        raise RuntimeError(f"连接本地 miniQMT 失败，请确认客户端已登录且路径正确：{qmt_path}")

    acc = StockAccount(account_id, "STOCK")
    raw_positions = trader.query_stock_positions(acc) or []
    result: List[Dict[str, Any]] = []
    for p in raw_positions:
        vol = int(getattr(p, "volume", 0))
        if vol <= 0:
            continue
        code = str(getattr(p, "stock_code", "")).split(".")[0].zfill(6)
        result.append(
            {
                "code": code,
                "name": "",
                "shares": vol,
                "available_shares": int(getattr(p, "can_use_volume", vol)),
                "cost_price": round(float(getattr(p, "open_price", 0.0)), 3),
            }
        )
    trader.stop()
    return result


def demo_positions() -> List[Dict[str, Any]]:
    return [
        {"code": "000795", "name": "英洛华", "shares": 2000, "available_shares": 2000, "cost_price": 13.42},
        {"code": "002439", "name": "启明星辰", "shares": 1000, "available_shares": 1000, "cost_price": 21.10},
    ]


def push_to_jingyu(api_base: str, jwt_token: str, positions: List[Dict[str, Any]], label: str) -> Dict[str, Any]:
    url = f"{api_base.rstrip('/')}/api/broker/sync"
    headers = {"Authorization": f"Bearer {jwt_token}", "Content-Type": "application/json"}
    payload = {
        "account_source": "qmt_live",
        "account_label": label,
        "replace_existing": True,
        "positions": positions,
    }
    with httpx.Client(timeout=12.0) as client:
        resp = client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        return resp.json()


def main() -> None:
    parser = argparse.ArgumentParser(description="鲸鱼智投 QMT/miniQMT 实盘持仓自动同步桥接器")
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="鲸鱼智投后端地址")
    parser.add_argument("--token", required=True, help="登录后获取的 JWT Bearer Token")
    parser.add_argument("--qmt-path", default="", help="本地 miniQMT 的 userdata_mini 路径")
    parser.add_argument("--account", default="", help="券商资金账号")
    parser.add_argument("--label", default="我的实盘QMT", help="账户展示名称")
    parser.add_argument("--interval", type=int, default=30, help="同步轮询间隔秒数（默认30秒）")
    parser.add_argument("--demo", action="store_true", help="使用演练样本持仓测试同步链路")
    parser.add_argument("--once", action="store_true", help="只同步一次后退出")
    args = parser.parse_args()

    while True:
        try:
            pos = demo_positions() if args.demo else read_positions_from_miniqmt(args.qmt_path, args.account)
            res = push_to_jingyu(args.api, args.token, pos, args.label)
            print(f"[OK] 已同步 {res.get('synced_count', 0)} 只持仓 | 触发预警 {res.get('alerts_count', 0)} 条 | {res.get('synced_at')}")
        except Exception as e:
            print(f"[ERR] 同步失败: {e}", file=sys.stderr)
        if args.once:
            break
        time.sleep(max(10, args.interval))


if __name__ == "__main__":
    main()
