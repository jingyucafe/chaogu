"""鲸鱼智投 - 全局配置与默认量化策略参数（映射手写笔记 8 条核心规则）"""

from pydantic import BaseModel, Field


class TailStrategyParams(BaseModel):
    """尾盘量化选股（14:30海选 + 复选精筛）可调参数"""

    # === 海选 4 条硬条件 ===
    pct_min: float = Field(3.0, ge=-10.0, le=20.0, description="海选① 最小涨幅(%)")
    pct_max: float = Field(5.0, ge=-10.0, le=20.0, description="海选① 最大涨幅(%)")
    volume_ratio_min: float = Field(1.0, ge=0.1, le=20.0, description="海选② 最小量比")
    turnover_min: float = Field(5.0, ge=0.0, le=50.0, description="海选② 最小换手率(%)")
    turnover_max: float = Field(10.0, ge=0.5, le=80.0, description="海选② 最大换手率(%)")
    market_cap_min: float = Field(50.0, ge=5.0, le=5000.0, description="海选③ 最小流通市值(亿)")
    market_cap_max: float = Field(200.0, ge=10.0, le=10000.0, description="海选③ 最大流通市值(亿)")
    require_volume_expand: bool = Field(True, description="海选④ 要求量能持续放大")
    require_ma_bullish: bool = Field(True, description="海选④ 要求均线发散多头向上")

    # === 复选 4 条精筛与风控 ===
    require_sector_resonance: bool = Field(True, description="复选① 要求板块行业共振（防一日游）")
    min_sector_pct: float = Field(1.0, ge=-5.0, le=10.0, description="复选① 所属板块最小涨幅(%)")
    max_position_percentile: float = Field(0.75, ge=0.2, le=1.0, description="复选② 最大60日位置分位（防高位滞涨诱多）")
    min_risk_reward_ratio: float = Field(1.5, ge=0.5, le=10.0, description="复选③ 最小盈亏比（筹码压力位 vs 止损位）")
    reject_tail_spike: bool = Field(True, description="复选④ 剔除尾盘偷袭拉升（防高位派发）")
    max_tail_spike_pct: float = Field(2.2, ge=0.5, le=8.0, description="复选④ 14:15-14:30最大允许突发拉升(%)")


DEFAULT_TAIL_PARAMS = TailStrategyParams()

# === 3.0 牛/震/熊三套自适应参数预设（联动第0条大盘温度）===
STRATEGY_PRESETS = {
    "bull": {
        "key": "bull",
        "name": "放量牛市进攻版",
        "desc": "大盘温度≥72分适用：适度放宽涨幅至3.5%~6.5%、换手至14%、市值至300亿，积极拥抱主升龙头",
        "params": TailStrategyParams(
            pct_min=3.5, pct_max=6.5, volume_ratio_min=1.2,
            turnover_min=5.0, turnover_max=14.0, market_cap_min=50.0, market_cap_max=300.0,
            min_sector_pct=1.2, max_position_percentile=0.82, min_risk_reward_ratio=1.3,
        ).model_dump(),
    },
    "balanced": {
        "key": "balanced",
        "name": "震荡标准版（手写笔记原版）",
        "desc": "大盘温度48~71分适用：严格执行3%~5%涨幅、5%~10%换手、50~200亿中盘黄金区间",
        "params": DEFAULT_TAIL_PARAMS.model_dump(),
    },
    "defense": {
        "key": "defense",
        "name": "弱市防守反抽版",
        "desc": "大盘温度<48分适用：收紧60日位置分位≤58%并提高盈亏比≥2.0，只做低位错杀强共振",
        "params": TailStrategyParams(
            pct_min=2.5, pct_max=4.5, volume_ratio_min=1.1,
            turnover_min=4.0, turnover_max=8.5, market_cap_min=60.0, market_cap_max=180.0,
            min_sector_pct=1.2, max_position_percentile=0.58, min_risk_reward_ratio=2.0,
        ).model_dump(),
    },
}


def select_adaptive_preset(market_temperature: int) -> dict:
    if market_temperature >= 72:
        return STRATEGY_PRESETS["bull"]
    if market_temperature < 48:
        return STRATEGY_PRESETS["defense"]
    return STRATEGY_PRESETS["balanced"]


APP_NAME = "鲸鱼智投"
APP_SLOGAN = "专业投研 · 聚焦价值 · 策略优良"
DATA_SOURCE_MODE = "auto"  # auto: 优先实时A股数据，异常时自动降级演示数据
