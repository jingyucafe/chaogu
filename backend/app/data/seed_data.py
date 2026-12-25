"""鲸鱼智投 - 高保真演示数据集（含完整60日K线、分时曲线、板块共振、三大投研专栏、7x24快讯）

用于：
1. 非交易时段 / 无网环境 / 首次部署立即可跑通完整体验；
2. 专门构造覆盖手写笔记 8 条规则（海选4条 + 复选4条）正反案例的股票池，便于策略调优测试。
"""

import math
from datetime import date, timedelta
from typing import Any, Dict, List


def _trading_dates(n: int = 60, end_date: date = date(2026, 12, 25)) -> List[str]:
    dates: List[str] = []
    cur = end_date
    while len(dates) < n:
        if cur.weekday() < 5:
            dates.append(cur.strftime("%Y-%m-%d"))
        cur -= timedelta(days=1)
    dates.reverse()
    return dates


def _generate_kline(
    base_price: float,
    today_pct: float,
    trend_mode: str = "bull_breakout",
    seed: int = 1,
) -> List[Dict[str, Any]]:
    """生成 60 日逼真 K 线（支持不同形态：低位企稳多头 / 高位滞涨诱多 / 震荡回调 / 主升浪）"""
    dates = _trading_dates(60)
    klines: List[Dict[str, Any]] = []
    price = base_price

    for i, d in enumerate(dates):
        wave = math.sin((i + seed * 3) * 0.35) * 0.008 + math.cos((i + seed) * 0.17) * 0.005

        if trend_mode == "bull_breakout":
            # 0-14日：前期高位平台；15-38日：回调筑底企稳；39-59日：温和放量、均线发散多头向上启动（位于60日中低位）
            if i < 14:
                drift = 0.0125
                vol_mult = 1.05
            elif i < 38:
                drift = -0.0135
                vol_mult = 0.72
            elif i < 52:
                drift = 0.0048
                vol_mult = 0.92 + (i - 38) * 0.02
            else:
                drift = 0.0105
                vol_mult = 1.25 + (i - 52) * 0.11
        elif trend_mode == "high_trap":
            # 连续大涨到60日高位区，近5日高位放巨量滞涨留长上影
            drift = 0.011 if i < 50 else 0.005
            vol_mult = 0.95 if i < 50 else 1.85 + (i - 50) * 0.10
        elif trend_mode == "main_wave":
            # 主升浪趋势王形态
            drift = 0.002 if i < 30 else 0.011
            vol_mult = 0.9 if i < 40 else 1.45
        else:
            # 震荡回落或弱势
            drift = 0.003 if i < 30 else -0.004
            vol_mult = 0.95 if i < 50 else 0.72

        if i == 59:
            pct = today_pct
        else:
            pct = round((drift + wave) * 100, 2)
            pct = max(-9.5, min(9.8, pct))

        open_p = round(price * (1 + (wave * 0.25)), 2)
        close_p = round(price * (1 + pct / 100.0), 2)
        if trend_mode == "high_trap" and i >= 55:
            high_p = round(max(open_p, close_p) * 1.038, 2)
            low_p = round(min(open_p, close_p) * 0.992, 2)
        else:
            high_p = round(max(open_p, close_p) * (1 + 0.009 + abs(wave) * 0.25), 2)
            low_p = round(min(open_p, close_p) * (1 - 0.008 - abs(wave) * 0.2), 2)

        base_vol = 85000 + (seed % 7) * 18000
        vol = int(base_vol * vol_mult * (1 + abs(pct) * 0.08))
        amount = round(vol * close_p * 100 / 1e8, 2)  # 亿元

        klines.append(
            {
                "date": d,
                "open": open_p,
                "close": close_p,
                "high": high_p,
                "low": low_p,
                "volume": vol,
                "amount": amount,
                "pct": pct,
            }
        )
        price = close_p

    return klines


def _generate_intraday(prev_close: float, today_pct: float, tail_spike: bool = False) -> Dict[str, Any]:
    """生成简化分时关键采样点（09:30 -> 14:30）及尾盘偷袭拉升检测指标"""
    points = []
    times = [
        "09:30", "10:00", "10:30", "11:00", "11:30",
        "13:00", "13:30", "14:00", "14:15", "14:30",
    ]
    if tail_spike:
        # 14:15 之前弱势横盘在 +0.6% 附近，最后15分钟突然偷袭拉升到 today_pct
        ratios = [0.05, 0.12, 0.08, 0.15, 0.14, 0.16, 0.18, 0.20, 0.22, 1.0]
    else:
        # 全天稳步推升，稳定运行在均价线上方
        ratios = [0.18, 0.32, 0.48, 0.56, 0.62, 0.70, 0.78, 0.86, 0.93, 1.0]

    for t, r in zip(times, ratios):
        p = round(prev_close * (1 + (today_pct * r) / 100.0), 2)
        points.append({"time": t, "price": p, "pct": round(today_pct * r, 2)})

    tail_15m_jump = round(points[-1]["pct"] - points[-2]["pct"], 2)
    above_avg_ratio = 0.35 if tail_spike else 0.88
    return {
        "points": points,
        "tail_15m_jump": tail_15m_jump,
        "above_avg_ratio": above_avg_ratio,
        "is_tail_spike": tail_spike,
    }


# 核心股票样本池：覆盖完美通过 8 条规则的标的 + 故意在海选/复选各环节被淘汰的对照样本
RAW_STOCK_SPECS = [
    # === 优质尾盘候选（全面通过海选4条 + 复选4条）===
    {
        "code": "000795", "name": "英洛华", "pinyin": "YLH", "sector": "稀土永磁",
        "sector_pct": 3.82, "sector_limit_up": 4, "price": 13.68, "pct": 4.27,
        "volume_ratio": 1.86, "turnover": 7.42, "market_cap": 155.1, "amount": 11.48,
        "next_day_high": 9.98, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 2.45, "early_vol_ratio": 2.8, "board_days": 1,
    },
    {
        "code": "300258", "name": "精锻科技", "pinyin": "JDKJ", "sector": "人形机器人",
        "sector_pct": 2.95, "sector_limit_up": 5, "price": 15.84, "pct": 4.12,
        "volume_ratio": 1.65, "turnover": 6.85, "market_cap": 76.3, "amount": 5.21,
        "next_day_high": 4.95, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 3.10, "early_vol_ratio": 3.4, "board_days": 0,
    },
    {
        "code": "002245", "name": "蔚蓝锂芯", "pinyin": "WLLX", "sector": "固态电池",
        "sector_pct": 2.64, "sector_limit_up": 3, "price": 14.32, "pct": 3.68,
        "volume_ratio": 1.52, "turnover": 6.18, "market_cap": 164.8, "amount": 10.12,
        "next_day_high": 3.70, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 1.95, "early_vol_ratio": 2.1, "board_days": 0,
    },
    {
        "code": "002472", "name": "双环传动", "pinyin": "SHCD", "sector": "机器人减速器",
        "sector_pct": 3.18, "sector_limit_up": 4, "price": 22.90, "pct": 4.55,
        "volume_ratio": 1.74, "turnover": 5.92, "market_cap": 189.6, "amount": 11.20,
        "next_day_high": 6.42, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 2.60, "early_vol_ratio": 2.9, "board_days": 0,
    },
    {
        "code": "603009", "name": "北特科技", "pinyin": "BTKJ", "sector": "人形机器人",
        "sector_pct": 2.95, "sector_limit_up": 5, "price": 31.45, "pct": 3.85,
        "volume_ratio": 1.92, "turnover": 8.14, "market_cap": 112.4, "amount": 9.15,
        "next_day_high": 7.86, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 3.80, "early_vol_ratio": 4.1, "board_days": 1,
    },
    {
        "code": "002017", "name": "东信和平", "pinyin": "DXHP", "sector": "量子科技",
        "sector_pct": 2.41, "sector_limit_up": 3, "price": 16.72, "pct": 3.42,
        "volume_ratio": 1.48, "turnover": 5.65, "market_cap": 97.1, "amount": 5.48,
        "next_day_high": 5.18, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 2.15, "early_vol_ratio": 2.6, "board_days": 0,
    },
    # === 复选阶段被风控拦截/预警的对照样本 ===
    {
        # 通过海选4条，但属于高位滞涨诱多（复选②）
        "code": "002101", "name": "广东鸿图", "pinyin": "GDHT", "sector": "汽车零部件",
        "sector_pct": 1.85, "sector_limit_up": 2, "price": 19.26, "pct": 4.62,
        "volume_ratio": 2.15, "turnover": 9.30, "market_cap": 127.8, "amount": 11.88,
        "next_day_high": 1.15, "trend_mode": "high_trap", "tail_spike": False,
        "early_gap": 4.80, "early_vol_ratio": 4.9, "board_days": 4,
    },
    {
        # 通过海选4条，但尾盘14:15后偷袭拉升（复选④）
        "code": "603221", "name": "爱丽家居", "pinyin": "ALJJ", "sector": "轻工家居",
        "sector_pct": 1.45, "sector_limit_up": 1, "price": 14.58, "pct": 4.48,
        "volume_ratio": 1.56, "turnover": 7.80, "market_cap": 68.5, "amount": 5.34,
        "next_day_high": -1.80, "trend_mode": "bull_breakout", "tail_spike": True,
        "early_gap": 3.55, "early_vol_ratio": 3.6, "board_days": 3,
    },
    {
        # 通过海选4条，但所属板块下跌无共振（复选① 一日游风险）
        "code": "603307", "name": "扬州金泉", "pinyin": "YZJQ", "sector": "纺织服饰",
        "sector_pct": -0.62, "sector_limit_up": 0, "price": 38.60, "pct": 3.35,
        "volume_ratio": 1.32, "turnover": 6.20, "market_cap": 54.2, "amount": 3.36,
        "next_day_high": 0.45, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 0.85, "early_vol_ratio": 1.2, "board_days": 0,
    },
    # === 海选阶段被淘汰样本（展示漏斗各层过滤效果）===
    {
        # 市值偏小 (<50亿)
        "code": "001326", "name": "联域股份", "pinyin": "LYGF", "sector": "光学光电子",
        "sector_pct": 1.92, "sector_limit_up": 2, "price": 34.20, "pct": 4.18,
        "volume_ratio": 1.68, "turnover": 8.40, "market_cap": 28.4, "amount": 2.38,
        "next_day_high": 3.90, "trend_mode": "bull_breakout", "tail_spike": False,
        "early_gap": 2.75, "early_vol_ratio": 3.1, "board_days": 0,
    },
    {
        # 换手率过高 (>10%) 且涨幅超 5%（归入短线强势股 / 早盘选股）
        "code": "002439", "name": "启明星辰", "pinyin": "QMXC", "sector": "网络安全",
        "sector_pct": 3.45, "sector_limit_up": 3, "price": 21.85, "pct": 9.98,
        "volume_ratio": 3.12, "turnover": 12.60, "market_cap": 216.0, "amount": 26.80,
        "next_day_high": 8.45, "trend_mode": "main_wave", "tail_spike": False,
        "early_gap": 4.25, "early_vol_ratio": 5.2, "board_days": 1,
    },
    {
        # 涨幅超 5%（归入短线强势股 / 龙虎榜明星）
        "code": "002212", "name": "天融信", "pinyin": "TRX", "sector": "软件开发",
        "sector_pct": 3.45, "sector_limit_up": 3, "price": 10.12, "pct": 10.00,
        "volume_ratio": 2.88, "turnover": 11.40, "market_cap": 119.5, "amount": 13.62,
        "next_day_high": 10.02, "trend_mode": "main_wave", "tail_spike": False,
        "early_gap": 3.92, "early_vol_ratio": 4.7, "board_days": 2,
    },
    {
        # 趋势王/稀土热点股
        "code": "002645", "name": "华宏科技", "pinyin": "HHKJ", "sector": "稀土永磁",
        "sector_pct": 3.82, "sector_limit_up": 4, "price": 11.48, "pct": 7.28,
        "volume_ratio": 2.45, "turnover": 10.85, "market_cap": 66.8, "amount": 7.25,
        "next_day_high": 6.15, "trend_mode": "main_wave", "tail_spike": False,
        "early_gap": 2.88, "early_vol_ratio": 3.8, "board_days": 1,
    },
    {
        # 连板强势股
        "code": "002104", "name": "恒宝股份", "pinyin": "HBGF", "sector": "量子科技",
        "sector_pct": 2.41, "sector_limit_up": 3, "price": 12.96, "pct": 9.95,
        "volume_ratio": 2.94, "turnover": 14.20, "market_cap": 91.6, "amount": 12.95,
        "next_day_high": 7.50, "trend_mode": "main_wave", "tail_spike": False,
        "early_gap": 4.10, "early_vol_ratio": 4.5, "board_days": 3,
    },
    {
        # 东方海洋（大家都在看热股）
        "code": "002086", "name": "东方海洋", "pinyin": "DFHY", "sector": "海洋经济",
        "sector_pct": 1.62, "sector_limit_up": 1, "price": 4.15, "pct": 3.75,
        "volume_ratio": 0.86, "turnover": 4.12, "market_cap": 81.2, "amount": 3.35,
        "next_day_high": 2.10, "trend_mode": "weak", "tail_spike": False,
        "early_gap": 1.45, "early_vol_ratio": 1.6, "board_days": 0,
    },
]


def build_seed_universe() -> List[Dict[str, Any]]:
    universe: List[Dict[str, Any]] = []
    for idx, spec in enumerate(RAW_STOCK_SPECS, start=1):
        klines = _generate_kline(
            base_price=round(spec["price"] * 0.84, 2),
            today_pct=spec["pct"],
            trend_mode=spec["trend_mode"],
            seed=idx,
        )
        # 校准最后一根 K 线收盘价与实时价一致
        scale = spec["price"] / klines[-1]["close"]
        for k in klines:
            k["open"] = round(k["open"] * scale, 2)
            k["close"] = round(k["close"] * scale, 2)
            k["high"] = round(max(k["high"] * scale, k["open"], k["close"]), 2)
            k["low"] = round(min(k["low"] * scale, k["open"], k["close"]), 2)
        prev_close = klines[-2]["close"]
        intraday = _generate_intraday(prev_close, spec["pct"], spec["tail_spike"])
        item = dict(spec)
        item["klines"] = klines
        item["intraday"] = intraday
        universe.append(item)
    return universe


# === 7x24 / 财经 / 公司 / 基金 四频道实时快讯 ===
NEWS_FEED: Dict[str, List[Dict[str, Any]]] = {
    "7x24": [
        {
            "id": "n1",
            "time": "20:37",
            "date_label": "今天，12月25日，周五",
            "content": "证监会就《加强资信评级机构从事证券评级业务备案管理的规定（征求意见稿）》公开征求意见，强化机构准入与日常备案规范。",
            "important": True,
        },
        {
            "id": "n2",
            "time": "19:50",
            "date_label": "今天，12月25日，周五",
            "content": "央行宣布开展2000亿元MLF操作，期限1年，保持年末银行体系流动性合理充裕。",
            "important": True,
        },
        {
            "id": "n3",
            "time": "19:15",
            "date_label": "今天，12月25日，周五",
            "content": "上交所发布关于进一步优化REITs发行交易机制有关事项的通知，鼓励长期价值投资理念与理性询价。",
            "important": False,
        },
        {
            "id": "n4",
            "time": "18:42",
            "date_label": "今天，12月25日，周五",
            "content": "自然资源部集中印发四份矿业权规范性文件，涵盖稀土、锂、高纯石英矿等19种战略性矿产规划与勘探。",
            "important": True,
        },
        {
            "id": "n5",
            "time": "17:20",
            "date_label": "今天，12月25日，周五",
            "content": "沪深两市今日成交额1.23万亿元，稀土永磁、量子科技、网络安全等方向资金逆势回流。",
            "important": False,
        },
    ],
    "财经": [
        {
            "id": "f1",
            "title": "监管层持续优化类平准基金机制，资本市场内在稳定性增强",
            "source": "上海证券报·中国证券网",
            "time": "19:45",
        },
        {
            "id": "f2",
            "title": "年末资金面平稳跨年，宽基ETF尾盘再现持续申购放量",
            "source": "证券时报网",
            "time": "18:30",
        },
        {
            "id": "f3",
            "title": "消费品以旧换新政策持续发力，全年带动相关消费品销售额超4万亿元",
            "source": "上海证券报·中国证券网",
            "time": "17:26",
        },
        {
            "id": "f4",
            "title": "多地加快推进商业航天与人形机器人产业链落地配套支持",
            "source": "财联社",
            "time": "16:18",
        },
    ],
    "公司": [
        {
            "id": "c1",
            "title": "启明星辰：智能体安全防护能力获最高等级评估，全年政企订单稳步增长",
            "source": "上海证券报·中国证券网",
            "time": "22:07",
        },
        {
            "id": "c2",
            "title": "精锻科技：深化人形机器人核心精密传动部件研发，已向多家头部客户送样",
            "source": "证券日报",
            "time": "21:15",
        },
        {
            "id": "c3",
            "title": "英洛华：钕铁硼永磁材料订单饱满，积极布局新能源与工业电机赛道",
            "source": "上海证券报·中国证券网",
            "time": "20:08",
        },
        {
            "id": "c4",
            "title": "双环传动：前三季度归母净利润稳步增长，机器人RV减速器产能持续释放",
            "source": "中国证券报",
            "time": "19:12",
        },
    ],
    "基金": [
        {
            "id": "j1",
            "title": "宽基ETF规模创新高，沪深300与中证A500成为增量资金核心配置方向",
            "source": "上海证券报·中国证券网",
            "time": "21:40",
        },
        {
            "id": "j2",
            "title": "科技龙头回暖带动主动权益基金净值修复，机器人与算力主题受关注",
            "source": "证券时报",
            "time": "19:50",
        },
        {
            "id": "j3",
            "title": "公募REITs发行交易机制持续优化，险资等长线资金加速入场配置",
            "source": "上海证券报·中国证券网",
            "time": "18:10",
        },
    ],
}


# === 三大投研专栏（财经早读 / 首席观点 / 龙虎榜复盘）===
RESEARCH_COLUMNS: Dict[str, Dict[str, Any]] = {
    "morning": {
        "key": "morning",
        "title": "财经早读",
        "followers": "86580人关注",
        "intro": "财经早读栏目是根据国内外财经类门户网站相关资讯编辑整理而成，让投资者可以更快、更清晰地了解到每日最新财经类新闻。",
        "badge_color": "#4F46E5",
        "articles": [
            {
                "id": "m-20261225",
                "title": "财经早读/2026年12月25日星期五",
                "published_at": "12-25 06:28",
                "reads": 982,
                "highlights": [
                    "1、监管层与央行沟通协调，进一步优化资本市场稳定机制",
                    "2、上交所发布优化REITs发行交易机制通知，鼓励长期价值投资",
                    "3、央行今日将开展2000亿元MLF操作，呵护年末流动性",
                ],
                "sections": [
                    {
                        "tag": "1.热点聚焦",
                        "items": [
                            "REITs发行交易机制优化：上交所发布进一步优化不动产投资信托基金发行交易机制通知，引导中长期资金配置。",
                            "战略性矿产新规落地：自然资源部印发四份矿业权规范性文件，稀土、锂等19种战略性矿产受市场关注。",
                        ],
                    },
                    {
                        "tag": "2.环球市场",
                        "items": [
                            "美股：三大指数小幅收涨，科技股表现稳健；圣诞节休市。",
                            "国际原油：WTI原油小幅回调，报收每桶80.63美元。",
                        ],
                    },
                    {
                        "tag": "3.宏观经济",
                        "items": [
                            "央行与证监会加强协同，推动支持资本市场两项工具高效落地。",
                            "央行开展2000亿元MLF操作，期限1年，平稳跨年流动性预期。",
                        ],
                    },
                    {
                        "tag": "4.产业观察",
                        "items": [
                            "人形机器人：多地发布2027年量产配套规划，减速器与丝杠环节景气度领先。",
                            "量子科技与网络安全：国际组织推动后量子密码迁移，国内相关信创标的获资金关注。",
                        ],
                    },
                ],
                "ipo": {
                    "new_stocks": "无",
                    "new_bonds": "壹连转债",
                    "listing_stocks": "羲禾科技",
                    "listing_bonds": "无",
                },
                "source": "公开财经资讯整理",
            },
            {
                "id": "m-20261224",
                "title": "财经早读/2026年12月24日星期四",
                "published_at": "12-24 06:30",
                "reads": 1045,
                "highlights": [
                    "1、人形机器人产业催化密集，核心零部件产业链关注度升温",
                    "2、年末存量博弈特征明显，关注成交量变化与主线承接",
                ],
                "sections": [
                    {
                        "tag": "1.热点聚焦",
                        "items": [
                            "工信部强调加快智能制造与高端装备国产替代步伐，核心零部件企业迎来订单验证期。",
                        ],
                    },
                    {
                        "tag": "2.产业观察",
                        "items": [
                            "固态电池产业链中试进度提速，材料端与设备端龙头维持高活跃度。",
                        ],
                    },
                ],
                "ipo": {"new_stocks": "无", "new_bonds": "无", "listing_stocks": "无", "listing_bonds": "无"},
                "source": "公开财经资讯整理",
            },
        ],
    },
    "chief": {
        "key": "chief",
        "title": "首席观点",
        "followers": "87776人关注",
        "intro": "首席观点栏目聚焦每日大盘结构、成交量演变与主线板块节奏，结合量化仓位信号提供盘前与盘后策略研判。",
        "badge_color": "#0284C7",
        "articles": [
            {
                "id": "c-20261225",
                "title": "冲关3600未果，题材分化加剧，紧盯量能与板块共振",
                "published_at": "12-25 16:27",
                "reads": 521,
                "sections": [
                    {
                        "tag": "市场判断",
                        "items": [
                            "今日A股冲高回落，沪指盘中触及3600点后震荡整理，两市成交额1.23万亿元，与昨日基本持平。",
                            "盘面呈现明显结构分化：银行与红利方向稳住指数，稀土永磁、量子科技与网络安全逆势活跃，前期高位连板题材出现兑现压力。",
                        ],
                    },
                    {
                        "tag": "投研结论",
                        "items": [
                            "年末最后几个交易日仍以存量博弈为主，选股核心在于「低位企稳 + 板块共振 + 温和放量」，严格回避高位放巨量滞涨与尾盘偷袭拉升的标的。",
                            "后续企稳反转的确认信号仍是两市成交额重回1.3万亿以上，且成长赛道出现持续领涨核心。",
                        ],
                    },
                ],
                "source": "鲸鱼智投投研团队",
            },
            {
                "id": "c-20261224",
                "title": "重结构轻指数，注意机器人板块分化，去弱留强",
                "published_at": "12-24 09:30",
                "reads": 440,
                "sections": [
                    {
                        "tag": "市场判断",
                        "items": [
                            "缩量震荡格局下，资金高度聚焦于具备产业落地预期的核心赛道，减速器、丝杠与本体龙头表现突出。",
                        ],
                    },
                    {
                        "tag": "投研结论",
                        "items": [
                            "坚持“只做回踩低吸、不追高位一致”原则，依托十全十美红色关注区间与筹码支撑位做好止损风控。",
                        ],
                    },
                ],
                "source": "鲸鱼智投投研团队",
            },
        ],
    },
    "lhb": {
        "key": "lhb",
        "title": "龙虎榜复盘",
        "followers": "83792人关注",
        "intro": "龙虎榜复盘是针对股票交易市场的深度分析和回顾栏目，聚焦大资金与机构席位动向、连板高度与市场情绪周期。",
        "badge_color": "#DC2626",
        "articles": [
            {
                "id": "l-20261225",
                "title": "12月25日龙虎榜复盘：两市成交1.23万亿，稀土与信创获资金逆势抢筹",
                "published_at": "12-25 17:25",
                "reads": 398,
                "market_sentiment": {
                    "turnover": "1.23万亿",
                    "turnover_diff": "较昨日放量282亿",
                    "up_down_ratio": "735 : 4788",
                    "limit_up_down": "29 : 90",
                    "promotion_rate": "37.5%",
                    "summary": "大盘震荡分化，高位题材退潮，但稀土永磁、软件开发与量子科技成为活跃资金避风港，短线风险充分释放后静待情绪修复节点。",
                },
                "top_funds": [
                    {
                        "code": "002439",
                        "name": "启明星辰",
                        "sector": "软件开发",
                        "net_buy": "3.15亿元",
                        "reason": "日涨幅偏离值达7%，机构与北向资金明显加仓，AI+安全智能体落地催化。",
                    },
                    {
                        "code": "002212",
                        "name": "天融信",
                        "sector": "软件开发",
                        "net_buy": "2.52亿元",
                        "reason": "连续三个交易日涨幅偏离值达20%，后量子密码迁移与智算云双重题材共振。",
                    },
                    {
                        "code": "002645",
                        "name": "华宏科技",
                        "sector": "稀土永磁",
                        "net_buy": "1.37亿元",
                        "reason": "日涨幅偏离值达7%，矿业权规范文件落地叠加稀土回收景气回升。",
                    },
                ],
                "ladder": [
                    {"level": "四板", "stocks": ["广东鸿图"]},
                    {"level": "三板", "stocks": ["爱丽家居", "恒宝股份"]},
                    {"level": "二板", "stocks": ["天融信", "大庆华科", "三峡新材", "中化装备"]},
                ],
                "source": "公开龙虎榜数据整理",
            },
            {
                "id": "l-20261224",
                "title": "12月24日龙虎榜复盘：机器人板块掀涨停潮，缩量企稳待放量确认",
                "published_at": "12-24 17:24",
                "reads": 470,
                "market_sentiment": {
                    "turnover": "1.20万亿",
                    "turnover_diff": "缩量至阶段地量",
                    "up_down_ratio": "3120 : 2105",
                    "limit_up_down": "62 : 14",
                    "promotion_rate": "41.2%",
                    "summary": "地量普涨反弹，机器人零部件方向成为绝对主线，关注次日量能能否持续放大。",
                },
                "top_funds": [
                    {
                        "code": "002472",
                        "name": "双环传动",
                        "sector": "机器人减速器",
                        "net_buy": "2.18亿元",
                        "reason": "机构席位大额净买入，减速器龙头放量突破平台。",
                    },
                ],
                "ladder": [
                    {"level": "三板", "stocks": ["广东鸿图"]},
                    {"level": "二板", "stocks": ["爱丽家居", "恒宝股份", "北特科技"]},
                ],
                "source": "公开龙虎榜数据整理",
            },
        ],
    },
}
