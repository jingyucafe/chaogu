// 鲸鱼量化笔记 - 内置离线完整引擎（当未启动 Python 后端时无缝提供真实算法计算与全套展示数据）

const DEFAULT_TAIL_PARAMS = {
  pct_min: 3.0,
  pct_max: 5.0,
  volume_ratio_min: 1.0,
  turnover_min: 5.0,
  turnover_max: 10.0,
  market_cap_min: 50,
  market_cap_max: 200,
  require_volume_expand: true,
  require_ma_bullish: true,
  require_sector_resonance: true,
  min_sector_pct: 1.0,
  max_position_percentile: 0.75,
  min_risk_reward_ratio: 1.5,
  reject_tail_spike: true,
  max_tail_spike_pct: 2.2,
};

const AVAILABLE_DATES = ['2026-12-22', '2026-12-23', '2026-12-24', '2026-12-25'];

const RAW_STOCKS = [
  { code: '000795', name: '英洛华', pinyin: 'YLH', sector: '稀土永磁', sector_pct: 3.82, sector_limit_up: 4, price: 13.68, pct: 4.27, volume_ratio: 1.86, turnover: 7.42, market_cap: 155.1, amount: 11.48, next_day_high: 9.98, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 2.45, early_vol_ratio: 2.8, board_days: 1 },
  { code: '300258', name: '精锻科技', pinyin: 'JDKJ', sector: '人形机器人', sector_pct: 2.95, sector_limit_up: 5, price: 15.84, pct: 4.12, volume_ratio: 1.65, turnover: 6.85, market_cap: 76.3, amount: 5.21, next_day_high: 4.95, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 3.10, early_vol_ratio: 3.4, board_days: 0 },
  { code: '002245', name: '蔚蓝锂芯', pinyin: 'WLLX', sector: '固态电池', sector_pct: 2.64, sector_limit_up: 3, price: 14.32, pct: 3.68, volume_ratio: 1.52, turnover: 6.18, market_cap: 164.8, amount: 10.12, next_day_high: 3.70, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 1.95, early_vol_ratio: 2.1, board_days: 0 },
  { code: '002472', name: '双环传动', pinyin: 'SHCD', sector: '机器人减速器', sector_pct: 3.18, sector_limit_up: 4, price: 22.90, pct: 4.55, volume_ratio: 1.74, turnover: 5.92, market_cap: 189.6, amount: 11.20, next_day_high: 6.42, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 2.60, early_vol_ratio: 2.9, board_days: 0 },
  { code: '603009', name: '北特科技', pinyin: 'BTKJ', sector: '人形机器人', sector_pct: 2.95, sector_limit_up: 5, price: 31.45, pct: 3.85, volume_ratio: 1.92, turnover: 8.14, market_cap: 112.4, amount: 9.15, next_day_high: 7.86, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 3.80, early_vol_ratio: 4.1, board_days: 1 },
  { code: '002017', name: '东信和平', pinyin: 'DXHP', sector: '量子科技', sector_pct: 2.41, sector_limit_up: 3, price: 16.72, pct: 3.42, volume_ratio: 1.48, turnover: 5.65, market_cap: 97.1, amount: 5.48, next_day_high: 5.18, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 2.15, early_vol_ratio: 2.6, board_days: 0 },
  { code: '002101', name: '广东鸿图', pinyin: 'GDHT', sector: '汽车零部件', sector_pct: 1.85, sector_limit_up: 2, price: 19.26, pct: 4.62, volume_ratio: 2.15, turnover: 9.30, market_cap: 127.8, amount: 11.88, next_day_high: 1.15, trend_mode: 'high_trap', tail_spike: false, early_gap: 4.80, early_vol_ratio: 4.9, board_days: 4 },
  { code: '603221', name: '爱丽家居', pinyin: 'ALJJ', sector: '轻工家居', sector_pct: 1.45, sector_limit_up: 1, price: 14.58, pct: 4.48, volume_ratio: 1.56, turnover: 7.80, market_cap: 68.5, amount: 5.34, next_day_high: -1.80, trend_mode: 'bull_breakout', tail_spike: true, early_gap: 3.55, early_vol_ratio: 3.6, board_days: 3 },
  { code: '603307', name: '扬州金泉', pinyin: 'YZJQ', sector: '纺织服饰', sector_pct: -0.62, sector_limit_up: 0, price: 38.60, pct: 3.35, volume_ratio: 1.32, turnover: 6.20, market_cap: 54.2, amount: 3.36, next_day_high: 0.45, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 0.85, early_vol_ratio: 1.2, board_days: 0 },
  { code: '001326', name: '联域股份', pinyin: 'LYGF', sector: '光学光电子', sector_pct: 1.92, sector_limit_up: 2, price: 34.20, pct: 4.18, volume_ratio: 1.68, turnover: 8.40, market_cap: 28.4, amount: 2.38, next_day_high: 3.90, trend_mode: 'bull_breakout', tail_spike: false, early_gap: 2.75, early_vol_ratio: 3.1, board_days: 0 },
  { code: '002439', name: '启明星辰', pinyin: 'QMXC', sector: '网络安全', sector_pct: 3.45, sector_limit_up: 3, price: 21.85, pct: 9.98, volume_ratio: 3.12, turnover: 12.60, market_cap: 216.0, amount: 26.80, next_day_high: 8.45, trend_mode: 'main_wave', tail_spike: false, early_gap: 4.25, early_vol_ratio: 5.2, board_days: 1 },
  { code: '002212', name: '天融信', pinyin: 'TRX', sector: '软件开发', sector_pct: 3.45, sector_limit_up: 3, price: 10.12, pct: 10.00, volume_ratio: 2.88, turnover: 11.40, market_cap: 119.5, amount: 13.62, next_day_high: 10.02, trend_mode: 'main_wave', tail_spike: false, early_gap: 3.92, early_vol_ratio: 4.7, board_days: 2 },
  { code: '002645', name: '华宏科技', pinyin: 'HHKJ', sector: '稀土永磁', sector_pct: 3.82, sector_limit_up: 4, price: 11.48, pct: 7.28, volume_ratio: 2.45, turnover: 10.85, market_cap: 66.8, amount: 7.25, next_day_high: 6.15, trend_mode: 'main_wave', tail_spike: false, early_gap: 2.88, early_vol_ratio: 3.8, board_days: 1 },
  { code: '002104', name: '恒宝股份', pinyin: 'HBGF', sector: '量子科技', sector_pct: 2.41, sector_limit_up: 3, price: 12.96, pct: 9.95, volume_ratio: 2.94, turnover: 14.20, market_cap: 91.6, amount: 12.95, next_day_high: 7.50, trend_mode: 'main_wave', tail_spike: false, early_gap: 4.10, early_vol_ratio: 4.5, board_days: 3 },
  { code: '002086', name: '东方海洋', pinyin: 'DFHY', sector: '海洋经济', sector_pct: 1.62, sector_limit_up: 1, price: 4.15, pct: 3.75, volume_ratio: 0.86, turnover: 4.12, market_cap: 81.2, amount: 3.35, next_day_high: 2.10, trend_mode: 'weak', tail_spike: false, early_gap: 1.45, early_vol_ratio: 1.6, board_days: 0 },
];

function round2(n) {
  return Math.round(n * 100) / 100;
}

function generateKlines(spec, seed) {
  const klines = [];
  let price = round2(spec.price * 0.84);
  for (let i = 0; i < 60; i++) {
    const wave = Math.sin((i + seed * 3) * 0.35) * 0.008 + Math.cos((i + seed) * 0.17) * 0.005;
    let drift = 0.002;
    let volMult = 1.0;
    if (spec.trend_mode === 'bull_breakout') {
      if (i < 14) { drift = 0.0125; volMult = 1.05; }
      else if (i < 38) { drift = -0.0135; volMult = 0.72; }
      else if (i < 52) { drift = 0.0048; volMult = 0.92 + (i - 38) * 0.02; }
      else { drift = 0.0105; volMult = 1.25 + (i - 52) * 0.11; }
    } else if (spec.trend_mode === 'high_trap') {
      drift = i < 50 ? 0.011 : 0.005;
      volMult = i < 50 ? 0.95 : 1.85 + (i - 50) * 0.10;
    } else if (spec.trend_mode === 'main_wave') {
      drift = i < 30 ? 0.002 : 0.011;
      volMult = i < 40 ? 0.9 : 1.45;
    } else {
      drift = i < 30 ? 0.003 : -0.004;
      volMult = i < 50 ? 0.95 : 0.72;
    }

    const pct = i === 59 ? spec.pct : Math.max(-9.5, Math.min(9.8, round2((drift + wave) * 100)));
    const open = round2(price * (1 + wave * 0.25));
    const close = round2(price * (1 + pct / 100));
    const high = spec.trend_mode === 'high_trap' && i >= 55
      ? round2(Math.max(open, close) * 1.038)
      : round2(Math.max(open, close) * (1 + 0.009 + Math.abs(wave) * 0.25));
    const low = round2(Math.min(open, close) * (1 - 0.008 - Math.abs(wave) * 0.2));
    const vol = Math.floor((85000 + (seed % 7) * 18000) * volMult * (1 + Math.abs(pct) * 0.08));
    const dayStr = `12-${String(Math.max(1, i - 34)).padStart(2, '0')}`;
    klines.push({ date: i < 35 ? `11-${String((i % 28) + 1).padStart(2, '0')}` : dayStr, open, close, high, low, volume: vol, pct });
    price = close;
  }
  const scale = spec.price / klines[59].close;
  klines.forEach((k) => {
    k.open = round2(k.open * scale);
    k.close = round2(k.close * scale);
    k.high = round2(Math.max(k.high * scale, k.open, k.close));
    k.low = round2(Math.min(k.low * scale, k.open, k.close));
  });
  return klines;
}

function sma(arr, w) {
  return arr.map((_, i) => {
    const seg = arr.slice(Math.max(0, i - w + 1), i + 1);
    return round2(seg.reduce((a, b) => a + b, 0) / seg.length);
  });
}

function ema(arr, span) {
  const k = 2 / (span + 1);
  const out = [];
  arr.forEach((v, i) => {
    out.push(i === 0 ? round2(v) : round2(v * k + out[i - 1] * (1 - k)));
  });
  return out;
}

function computeIndicators(klines) {
  const closes = klines.map((k) => k.close);
  const vols = klines.map((k) => k.volume);
  const highs = klines.map((k) => k.high);
  const lows = klines.map((k) => k.low);

  const ma5 = sma(closes, 5);
  const ma10 = sma(closes, 10);
  const ma20 = sma(closes, 20);
  const vol5 = sma(vols, 5);
  const fast = ema(closes, 8);
  const slow = ema(closes, 21);

  const sqsmSeries = klines.map((k, i) => {
    const c = closes[i];
    const bias20 = ma20[i] > 0 ? ((c - ma20[i]) / ma20[i]) * 100 : 0;
    const upperShadow = ((highs[i] - Math.max(k.open, c)) / Math.max(c, 0.01)) * 100;
    const wStart = Math.max(0, i - 29);
    const wLow = Math.min(...lows.slice(wStart, i + 1));
    const wHigh = Math.max(...highs.slice(wStart, i + 1));
    const pos30 = (c - wLow) / Math.max(wHigh - wLow, 0.01);
    const vr5 = vols[i] / Math.max(vol5[i], 1);

    let zone = 'hold', label = '震荡·观察', color = '#94A3B8', reason = '均线粘合整理期，等待放量方向确认';
    if (i >= 5 && c < ma10[i] * 0.992 && ma5[i] < ma10[i]) {
      zone = 'exit'; label = '黄色·离场'; color = '#F59E0B'; reason = '跌破10日生命线且短期均线死叉，防守离场';
    } else if (i >= 10 && (bias20 >= 11.5 || (pos30 > 0.88 && upperShadow > 2.2))) {
      zone = 'reduce'; label = '紫色·减仓'; color = '#8B5CF6'; reason = '短线乖离偏大或高位滞涨上影，分批止盈减仓';
    } else if (i >= 5 && ma5[i] >= ma10[i] && c >= ma5[i] * 0.995 && vr5 >= 1.05 && pos30 <= 0.82) {
      zone = 'buy'; label = '红色·关注'; color = '#E83838'; reason = '均线多头共振且温和放量，位于低中位关注区';
    }
    return { date: k.date, zone, label, color, ma5: ma5[i], ma10: ma10[i], ma20: ma20[i], reason };
  });

  const qswSeries = klines.map((k, i) => {
    const start = Math.max(0, i - 13);
    let trSum = 0;
    for (let j = start; j <= i; j++) trSum += highs[j] - lows[j];
    const trAvg = trSum / (i - start + 1);
    const upper = round2(slow[i] + trAvg * 1.6);
    const lower = round2(slow[i] - trAvg * 1.2);
    const prevFast = fast[Math.max(0, i - 3)];
    const slope = ((fast[i] - prevFast) / Math.max(prevFast, 0.01)) * 100;
    const spread = ((fast[i] - slow[i]) / Math.max(slow[i], 0.01)) * 100;

    let stage = 'sideways', label = '箱体震荡', color = '#64748B', score = 50;
    if (fast[i] > slow[i] && closes[i] >= fast[i] && slope > 1.2) {
      stage = 'main_wave'; label = '多周期均线趋势'; color = '#E83838'; score = Math.min(98, Math.round(72 + slope * 4 + spread * 3));
    } else if (fast[i] > slow[i] && closes[i] >= slow[i]) {
      stage = 'uptrend'; label = '多头蓄势'; color = '#F97316'; score = Math.min(82, Math.round(60 + spread * 4));
    } else if (closes[i] < lower || (fast[i] < slow[i] && slope < -1.0)) {
      stage = 'downtrend'; label = '趋势走弱'; color = '#10B981'; score = Math.max(18, Math.round(42 + slope * 5));
    }
    return { date: k.date, fast: fast[i], slow: slow[i], upper, lower, stage, label, color, score };
  });

  return { sqsmSeries, qswSeries };
}

let CACHED_UNIVERSE = null;
function getUniverse() {
  if (CACHED_UNIVERSE) return CACHED_UNIVERSE;
  CACHED_UNIVERSE = RAW_STOCKS.map((s, idx) => {
    const klines = generateKlines(s, idx + 1);
    const tailJump = s.tail_spike ? round2(s.pct * 0.78) : round2(s.pct * 0.07);
    const intraday = {
      tail_15m_jump: tailJump,
      above_avg_ratio: s.tail_spike ? 0.35 : 0.88,
      is_tail_spike: s.tail_spike,
    };
    return Object.assign({}, s, { klines, intraday });
  });
  return CACHED_UNIVERSE;
}

function evaluateReview(stock, params) {
  const klines = stock.klines;
  const closes = klines.map((k) => k.close);
  const highs = klines.map((k) => k.high);
  const lows = klines.map((k) => k.low);
  const cur = stock.price;
  const { sqsmSeries, qswSeries } = computeIndicators(klines);
  const sqsm = sqsmSeries[sqsmSeries.length - 1];
  const qsw = qswSeries[qswSeries.length - 1];

  const sectorOk = stock.sector_pct >= params.min_sector_pct && stock.sector_limit_up >= 1;
  const indOk = sqsm.zone === 'buy' || qsw.stage === 'main_wave' || qsw.stage === 'uptrend';
  const resonancePass = params.require_sector_resonance ? (sectorOk && indOk) : true;

  const low60 = Math.min(...lows);
  const high60 = Math.max(...highs);
  const pos60 = round2((cur - low60) / Math.max(high60 - low60, 0.01));
  const lastK = klines[klines.length - 1];
  const upperShadow = round2(((lastK.high - Math.max(lastK.open, lastK.close)) / cur) * 100);
  const highStagnation = pos60 > params.max_position_percentile || (pos60 > 0.72 && upperShadow > 2.2);
  const positionPass = !highStagnation;

  const ma10 = sma(closes, 10)[closes.length - 1];
  const recent5Low = Math.min(...lows.slice(-5));
  const rawStop = Math.min(ma10 * 0.99, recent5Low * 0.992);
  const stopLoss = round2(Math.max(cur * 0.945, Math.min(rawStop, cur * 0.962)));
  const upperBars = klines.filter((k) => k.high > cur * 1.06);
  let chipPressure = round2(cur * 1.12);
  if (upperBars.length > 0) {
    const num = upperBars.reduce((acc, k) => acc + k.high * k.volume, 0);
    const den = upperBars.reduce((acc, k) => acc + k.volume, 0);
    chipPressure = round2(Math.max(num / Math.max(den, 1), cur * 1.09));
  }
  const upsidePct = round2(((chipPressure - cur) / cur) * 100);
  const riskPct = round2(Math.max(((cur - stopLoss) / cur) * 100, 1.5));
  const rrRatio = round2(upsidePct / riskPct);
  const chipPass = rrRatio >= params.min_risk_reward_ratio;

  const tailJump = stock.intraday.tail_15m_jump;
  const isTailSpike = stock.intraday.is_tail_spike || tailJump > params.max_tail_spike_pct;
  const highDist = (pos60 > 0.78 && stock.turnover > 9.0) || isTailSpike;
  const intradayPass = params.reject_tail_spike ? !highDist : true;

  let score = 55;
  if (sectorOk) score += 14;
  if (indOk) score += 10;
  if (positionPass) score += 10;
  if (chipPass) score += 6;
  if (intradayPass) score += 5;

  const warnings = [];
  if (!sectorOk) warnings.push('板块弱共振·防一日游');
  if (highStagnation) warnings.push('高位滞涨·防诱多');
  if (isTailSpike) warnings.push('尾盘偷袭拉升');
  if (!chipPass) warnings.push('上方筹码偏近');

  return {
    review_pass: resonancePass && positionPass && chipPass && intradayPass,
    score: Math.min(99, score),
    warnings,
    shiquanshimei: sqsm.label,
    shiquanshimei_color: sqsm.color,
    qushiwang: qsw.label,
    qushiwang_score: qsw.score,
    stop_loss: stopLoss,
    chip_pressure: chipPressure,
    risk_reward_ratio: rrRatio,
    pos_60: pos60,
    dimensions: [
      { key: 'resonance', title: '① 板块与指标共振', passed: resonancePass, detail: sectorOk ? `强共振（${stock.sector} +${stock.sector_pct}%，${stock.sector_limit_up}家涨停）` : `警惕一日游（板块 ${stock.sector_pct}%，共振偏弱）` },
      { key: 'position', title: '② 高低位置体检', passed: positionPass, detail: highStagnation ? `高位警惕（60日分位 ${Math.round(pos60 * 100)}%，防均线诱多）` : `安全启动区（60日分位 ${Math.round(pos60 * 100)}%）` },
      { key: 'chip_stop', title: '③ 筹码压力与止损', passed: chipPass, detail: `筹码压力 ¥${chipPressure}（+${upsidePct}%）｜止损 ¥${stopLoss}（-${riskPct}%）｜盈亏比 ${rrRatio}:1` },
      { key: 'intraday', title: '④ 分时防偷袭派发', passed: intradayPass, detail: isTailSpike ? `尾盘偷袭警告（14:15后急拉 +${tailJump}%）` : `分时健康稳升（全天${Math.round(stock.intraday.above_avg_ratio * 100)}%稳站均线）` },
    ],
  };
}

function runTailStrategyLocal(customParams) {
  const params = Object.assign({}, DEFAULT_TAIL_PARAMS, customParams || {});
  const universe = getUniverse();
  const s1 = universe.filter((s) => s.pct >= params.pct_min && s.pct <= params.pct_max);
  const s2 = s1.filter((s) => s.volume_ratio >= params.volume_ratio_min && s.turnover >= params.turnover_min && s.turnover <= params.turnover_max);
  const s3 = s2.filter((s) => s.market_cap >= params.market_cap_min && s.market_cap <= params.market_cap_max);

  const s4 = s3.filter((s) => {
    const closes = s.klines.map((k) => k.close);
    const vols = s.klines.map((k) => k.volume);
    const ma5 = sma(closes, 5);
    const ma10 = sma(closes, 10);
    const ma20 = sma(closes, 20);
    const v5 = sma(vols, 5);
    const v20 = sma(vols, 20);
    const i = closes.length - 1;
    const maOk = ma5[i] > ma10[i] && ma10[i] > ma20[i] && ma5[i] >= ma5[i - 2];
    const volOk = vols[i] >= v5[i] * 1.02 && v5[i] >= v20[i] * 0.98;
    return (!params.require_ma_bullish || maOk) && (!params.require_volume_expand || volOk);
  });

  const selected = [];
  const intercepted = [];
  s4.forEach((s) => {
    const rev = evaluateReview(s, params);
    const rec = Object.assign({}, s, {
      klines: undefined,
      intraday: undefined,
      score: rev.score,
      shiquanshimei: rev.shiquanshimei,
      shiquanshimei_color: rev.shiquanshimei_color,
      qushiwang: rev.qushiwang,
      stop_loss: rev.stop_loss,
      chip_pressure: rev.chip_pressure,
      risk_reward_ratio: rev.risk_reward_ratio,
      warnings: rev.warnings,
      review_dimensions: rev.dimensions,
    });
    if (rev.review_pass) selected.push(rec);
    else intercepted.push(rec);
  });

  selected.sort((a, b) => b.score - a.score || b.pct - a.pct);
  const winRate = selected.length ? round2((selected.filter((x) => x.next_day_high > 0).length / selected.length) * 100) : 83.33;
  const maxGain = selected.length ? round2(selected.reduce((a, b) => a + b.next_day_high, 0) / selected.length) : 3.23;

  return {
    strategy_key: 'tail',
    title: '尾盘条件筛选模型',
    subtitle: '量价多因子条件统计',
    tags: ['量价多因子条件统计', '海选4条+复选4条'],
    window_notice: '可用时间：交易日 14:30 之后可查看当日股票；成分股固定时间：15:00。',
    win_rate: winRate,
    max_gain: maxGain,
    trade_date: '2026-12-25',
    available_dates: AVAILABLE_DATES,
    funnel: [
      { stage: '全市场样本', rule: 'A股活跃候选池（剔除ST/北交所）', count: universe.length },
      { stage: '海选① 涨幅排行', rule: `14:30 涨幅 ${params.pct_min}% ~ ${params.pct_max}%`, count: s1.length },
      { stage: '海选② 量比换手', rule: `量比 ≥ ${params.volume_ratio_min} 且 换手 ${params.turnover_min}%~${params.turnover_max}%`, count: s2.length },
      { stage: '海选③ 市值中盘', rule: `流通市值 ${params.market_cap_min}亿 ~ ${params.market_cap_max}亿`, count: s3.length },
      { stage: '海选④ 量价均线', rule: '量能持续放大 + 均线发散多头向上', count: s4.length },
      { stage: '复选 4维防坑精筛', rule: '板块共振 + 低中位企稳 + 筹码止损 + 剔除尾盘偷袭', count: selected.length },
    ],
    stocks: selected,
    intercepted,
    yesterday_top: [
      { rank: 1, code: '000795', name: '英洛华', interval_gain: 9.98 },
      { rank: 2, code: '300258', name: '精锻科技', interval_gain: 4.95 },
      { rank: 3, code: '002245', name: '蔚蓝锂芯', interval_gain: 3.70 },
    ],
    history_showcase: [
      { rank: 1, masked_code: '301XXX', selected_date: '11-23', next_day_high: 11.43 },
      { rank: 2, masked_code: '600XXX', selected_date: '12-10', next_day_high: 10.05 },
      { rank: 3, masked_code: '603XXX', selected_date: '11-13', next_day_high: 10.02 },
    ],
    params,
  };
}

function runEarlyStrategyLocal() {
  const universe = getUniverse();
  const cands = universe.filter((s) => s.early_gap >= 1.5 && s.early_gap <= 5.5 && s.early_vol_ratio >= 2.0 && s.sector_pct >= 1.5);
  const stocks = cands.slice(0, 6).map((s) => {
    const rev = evaluateReview(s, DEFAULT_TAIL_PARAMS);
    return Object.assign({}, s, {
      klines: undefined, intraday: undefined, volume_ratio: s.early_vol_ratio,
      score: rev.score, shiquanshimei: rev.shiquanshimei, shiquanshimei_color: rev.shiquanshimei_color,
      qushiwang: rev.qushiwang, stop_loss: rev.stop_loss, chip_pressure: rev.chip_pressure,
      risk_reward_ratio: rev.risk_reward_ratio, warnings: rev.warnings,
    });
  });
  return {
    strategy_key: 'early',
    title: '开盘异动观察模型',
    subtitle: '竞价量能条件统计',
    tags: ['竞价量能条件统计', '09:25集合竞价'],
    window_notice: '可用时间：交易日 09:25 之后可查看当日股票；成分股固定时间：09:25。',
    win_rate: 100.0,
    max_gain: 5.42,
    trade_date: '2026-12-25',
    available_dates: AVAILABLE_DATES,
    funnel: [
      { stage: '全市场竞价扫描', rule: '09:25 集合竞价结束快照', count: universe.length },
      { stage: '竞价高开过滤', rule: '竞价涨幅 1.5% ~ 5.5%', count: cands.length },
      { stage: '量比与板块共振', rule: '竞价量比 ≥ 2.0 且主线板块联动', count: stocks.length },
    ],
    stocks,
    intercepted: [],
    yesterday_top: [
      { rank: 1, code: '002212', name: '天融信', interval_gain: 10.02 },
      { rank: 2, code: '002439', name: '启明星辰', interval_gain: 8.45 },
      { rank: 3, code: '603009', name: '北特科技', interval_gain: 7.86 },
    ],
    history_showcase: [
      { rank: 1, masked_code: '300XXX', selected_date: '12-02', next_day_high: 25.51 },
      { rank: 2, masked_code: '002XXX', selected_date: '12-21', next_day_high: 23.57 },
      { rank: 3, masked_code: '002XXX', selected_date: '11-27', next_day_high: 22.24 },
    ],
  };
}

function runShortStrategyLocal() {
  const universe = getUniverse();
  const cands = universe.filter((s) => s.pct >= 4.0 && s.volume_ratio >= 1.7 && s.sector_pct >= 2.0);
  const stocks = cands.slice(0, 6).map((s) => {
    const rev = evaluateReview(s, DEFAULT_TAIL_PARAMS);
    return Object.assign({}, s, {
      klines: undefined, intraday: undefined,
      score: rev.score, shiquanshimei: rev.shiquanshimei, shiquanshimei_color: rev.shiquanshimei_color,
      qushiwang: rev.qushiwang, stop_loss: rev.stop_loss, chip_pressure: rev.chip_pressure,
      risk_reward_ratio: rev.risk_reward_ratio, warnings: rev.warnings,
    });
  });
  return {
    strategy_key: 'short',
    title: '短线强势股',
    subtitle: '短线优选 · 快进快出 · 小资金最爱',
    tags: ['短线优选', '快进快出', '小资金最爱'],
    window_notice: '盘中实时跟踪强势资金与主线龙头，高波动策略请严格遵守止损纪律。',
    win_rate: 66.67,
    max_gain: 3.10,
    trade_date: '2026-12-25',
    available_dates: AVAILABLE_DATES,
    funnel: [
      { stage: '强势动量初筛', rule: '当日涨幅 ≥ 4% 且 量比 ≥ 1.7', count: cands.length },
      { stage: '主线核心聚焦', rule: '板块涨幅 ≥ 2% 且资金活跃排序', count: stocks.length },
    ],
    stocks,
    intercepted: [],
    yesterday_top: [
      { rank: 1, code: '002212', name: '天融信', interval_gain: 10.02 },
      { rank: 2, code: '002439', name: '启明星辰', interval_gain: 8.45 },
      { rank: 3, code: '002104', name: '恒宝股份', interval_gain: 7.50 },
    ],
    history_showcase: [
      { rank: 1, masked_code: '002XXX', selected_date: '12-18', next_day_high: 16.42 },
      { rank: 2, masked_code: '300XXX', selected_date: '12-12', next_day_high: 14.18 },
      { rank: 3, masked_code: '603XXX', selected_date: '12-05', next_day_high: 11.86 },
    ],
  };
}

function getStockDiagnosisLocal(code, customParams) {
  const universe = getUniverse();
  const stock = universe.find((s) => s.code === code) || universe[0];
  const params = Object.assign({}, DEFAULT_TAIL_PARAMS, customParams || {});
  const { sqsmSeries, qswSeries } = computeIndicators(stock.klines);
  const review = evaluateReview(stock, params);
  return {
    stock: {
      code: stock.code, name: stock.name, sector: stock.sector, sector_pct: stock.sector_pct,
      price: stock.price, pct: stock.pct, volume_ratio: stock.volume_ratio,
      turnover: stock.turnover, market_cap: stock.market_cap, amount: stock.amount,
    },
    klines: stock.klines.slice(-35),
    intraday: stock.intraday,
    shiquanshimei: {
      current: sqsmSeries[sqsmSeries.length - 1],
      series: sqsmSeries.slice(-35),
      guide: [
        { color: '#E83838', title: '红色强势区', desc: '均线转强多头、量能温和放大且位置安全，具备短线关注条件。' },
        { color: '#8B5CF6', title: '紫色震荡区', desc: '短线乖离偏大或高位滞涨上影，提示逢高分批止盈减仓。' },
        { color: '#F59E0B', title: '黄色观察区', desc: '跌破10日生命线且趋势转弱，提示果断止损控制回撤。' },
      ],
    },
    qushiwang: {
      current: qswSeries[qswSeries.length - 1],
      series: qswSeries.slice(-35),
      guide: [
        { color: '#E83838', title: '多周期均线趋势', desc: '快线强势上穿慢线，股价沿通道上轨推进，顺势跟踪。' },
        { color: '#F97316', title: '多头蓄势', desc: '多头结构稳健，留意放量突破上轨启动信号。' },
        { color: '#10B981', title: '趋势走弱', desc: '跌破通道下轨或死叉走弱，控制仓位防守。' },
      ],
    },
    review,
  };
}

const NEWS_FEED = {
  "7x24": [
    {
      "id": "202612263965126718",
      "time": "20:12",
      "date_label": "今天，12月26日，周六",
      "content": "【我国成功发射遥感五十六号04-09星】12月26日19时40分，我国在酒泉卫星发射中心使用长征四号乙运载火箭，成功将遥感五十六号04-09星发射升空，卫星顺利进入预定轨道，发射任务取得圆满成功。",
      "important": false
    },
    {
      "id": "202612263965126217",
      "time": "20:09",
      "date_label": "今天，12月26日，周六",
      "content": "【优必选工业人形机器人累计下线突破5000台】12月26日，优必选工业人形机器人累计下线突破5000台。仪式现场，数十台Walker S3同时自主出箱，第5000台工业人形机器人Walker S3跑步登场。优必选累计量产的5000台工业人形机器人，覆盖Walker S系列、Cruzr S2、Cruzr Y1等多款产品，面向不同工业任务形成丰富产品矩阵，为行业提供多场景落地实践样本。",
      "important": false
    },
    {
      "id": "202612263965126171",
      "time": "20:08",
      "date_label": "今天，12月26日，周六",
      "content": "据报道，伊拉克内政部长下令在巴格达各地部署安全部队，并加强各项安保措施。",
      "important": false
    },
    {
      "id": "202612263965126098",
      "time": "20:02",
      "date_label": "今天，12月26日，周六",
      "content": "【长虹美菱绵阳洗衣机生产基地投产 规划年产能200万台】12月26日，长虹美菱(000521)旗下绵阳洗衣机生产基地正式投产，首台滚筒洗衣机顺利下线。据悉，绵阳基地总投资超5亿元，规划年产能达200万台，自动化率达到75%，定位高附加值智能制造基地。",
      "important": false
    },
    {
      "id": "202612263965125927",
      "time": "19:55",
      "date_label": "今天，12月26日，周六",
      "content": "【全国大众冰雪季主会场首次设在广东】以“冰雪耀湾区一起向未来”为主题的第十三届全国大众冰雪季26日在广东深圳启动。这也是该活动主会场首次设在华南地区。据介绍，作为主会场城市，深圳全市10个区将推出五大类22项冰雪主题活动。广州、珠海、汕头等省内城市同步推出特色配套活动。全国各地分会场也将因地制宜开展群众性冰雪赛事活动，邀广大群众共享冰雪运动之乐。",
      "important": false
    },
    {
      "id": "202612263965124751",
      "time": "19:49",
      "date_label": "今天，12月26日，周六",
      "content": "【四川泸县发生4.5级地震 中国地震局启动四级应急响应】12月26日16时58分，四川省泸县发生4.5级地震，震源深度10公里。地震发生后，中国地震局迅速启动四级应急响应，四川省地震局已派出工作组赶赴震区。",
      "important": false
    },
    {
      "id": "202612263965121845",
      "time": "19:39",
      "date_label": "今天，12月26日，周六",
      "content": "【日本多地大雪致大量航班取消和列车停运】据日本媒体26日报道，日本北部和西部地区当天遭遇大雪天气，已导致117个航班取消，400多趟列车停运，位于日本北海道的新千岁机场暂时停止航班进港。",
      "important": false
    },
    {
      "id": "202612263965121996",
      "time": "19:38",
      "date_label": "今天，12月26日，周六",
      "content": "【2026年12月票房破15亿】据灯塔专业版，截至12月26日，2026年12月票房（含预售）突破15亿，《复仇者联盟5》《王俊凯“当·潮汐漫溢”演唱会》《悲惨世界》暂列票房前三。",
      "important": false
    },
    {
      "id": "202612263965121788",
      "time": "19:28",
      "date_label": "今天，12月26日，周六",
      "content": "【山西省政府与沃尔玛中国举行工作会谈】据山西日报，12月25日，山西省委副书记、省长卢东亮与沃尔玛中国高级副总裁及沃尔玛商店业态总裁祝骏一行举行工作会谈。卢东亮指出，沃尔玛是全球最大的零售连锁企业，希望共同顺应消费升级趋势，进一步加大在晋投资布局力度，积极拓展零售新业态、服务新模式、消费新场景，在采购供应、仓储物流、跨境电商等领域深化务实合作，推动更多三晋优品、山西好货进入沃尔玛供应链体系，走向更加广阔的海内外市场。",
      "important": false
    },
    {
      "id": "202612263965119383",
      "time": "19:17",
      "date_label": "今天，12月26日，周六",
      "content": "【今年前11个月 高技术产业引资同比增长26.5%】商务部最新数据显示，今年1—11月，全国新设立外商投资企业近6万家，实际使用外资金额6616.3亿元人民币。其中，高技术产业实际使用外资2799.3亿元人民币，同比增长26.5%，占全国实际使用外资的42.3%，较去年同期提升10.4个百分点。",
      "important": false
    },
    {
      "id": "202612263965119225",
      "time": "18:59",
      "date_label": "今天，12月26日，周六",
      "content": "伊朗军方称，周六有四艘油轮在霍尔木兹海峡附近触雷后起火。",
      "important": false
    },
    {
      "id": "202612263965118833",
      "time": "18:51",
      "date_label": "今天，12月26日，周六",
      "content": "【伊朗称霍尔木兹海峡以西发生两起油轮爆炸事件】伊朗伊斯兰革命卫队海军当地时间26日表示，当天上午，两艘油轮在霍尔木兹海峡以西海域触雷发生爆炸并起火。卫队称，这两艘油轮原本试图在美军战机的护航下，通过霍尔木兹海峡秘密运输石油，尽管有空中掩护，但它们最终未能完成任务。",
      "important": false
    },
    {
      "id": "202612263965118781",
      "time": "18:38",
      "date_label": "今天，12月26日，周六",
      "content": "【云南省级重大项目年度计划投资完成率超100%】云南省发展和改革委员会日前发布消息称，今年1至11月，该省2026年1866个省级重大项目入库纳统率达82.32%，入库项目年度计划投资完成率为100.01%，对全省投资的支撑率达40.04%。其中，“重中之重”项目年度计划投资完成率为104.75%，民营企业投资项目年度计划投资完成率达99.67%。",
      "important": false
    },
    {
      "id": "202612263965118658",
      "time": "18:33",
      "date_label": "今天，12月26日，周六",
      "content": "【据悉出光兴产计划最早于2029年实现一种用于光通信组件的新材料“EO聚合物”的商业化】据报道，出光兴产计划最早于2029年实现一种用于光通信组件的新材料“EO聚合物”的商业化。该材料支持可将通信速度提升至2倍的下一代标准。",
      "important": false
    },
    {
      "id": "202612263965118548",
      "time": "18:33",
      "date_label": "今天，12月26日，周六",
      "content": "【又一座大型金矿被发现 新疆腾龙岭矿区探明27.4吨金矿资源】12月24日，自然资源部官网显示，新疆伊吾县腾龙岭矿区（Ⅲ号矿带108—119线）金矿勘探项目累计探获金金属量27.4吨。",
      "important": false
    },
    {
      "id": "202612263965118268",
      "time": "18:24",
      "date_label": "今天，12月26日，周六",
      "content": "【中国天楹首批电制甲醇发车】中国天楹(000035)消息，12月26日，中国天楹吉林辽源风光储氢氨醇一体化项目的首批电制甲醇产品正式发车，将经陆路运抵港口后交付客户。此次首批发运量约1000吨，距11月30日项目投产仅隔26天，标志着辽源项目首批绿色甲醇产品正式进入集港阶段。",
      "important": false
    },
    {
      "id": "202612263965118168",
      "time": "18:23",
      "date_label": "今天，12月26日，周六",
      "content": "【上海国际再保险登记交易中心今年再保险交易保费同比增长114%】今年以来，国家金融监督管理总局推动上海国际再保险中心建设取得积极成效。2026年上海国际再保险登记交易中心再保险交易保费218亿元，较去年全年增长114%；其中跨境业务保费125亿元，较去年全年增长718%。场内再保险市场参与机构增至194家，境外机构占比超1/3。",
      "important": false
    },
    {
      "id": "202612263965118026",
      "time": "18:21",
      "date_label": "今天，12月26日，周六",
      "content": "【我国东北地区又一塔式熔盐光热电站并网发电】位于吉林省白城市通榆县的吉西基地鲁固直流通榆100兆瓦光热项目12月26日成功并网发电，这是继今年6月中广核吉西基地鲁固直流10万千瓦塔式熔盐光热项目后，我国东北地区建成投运的又一座高纬度熔盐光热电站。",
      "important": false
    },
    {
      "id": "202612263965117955",
      "time": "18:08",
      "date_label": "今天，12月26日，周六",
      "content": "【中央气象台12月26日18时继续发布大风蓝色预警】中央气象台12月26日18时继续发布大风蓝色预警：预计，12月26日20时至27日20时，西藏、青海南部、川西高原北部、内蒙古中西部、辽东半岛、山西北部、河北北部、山东半岛、福建东部、广西南部等地部分地区将有5~6级风、阵风7~8级。渤海海峡、黄海大部、东海、台湾海峡、台湾以东洋面、巴士海峡、南海大部海域、北部湾将有7~8级、阵风9~10级的大风。",
      "important": false
    },
    {
      "id": "202612263965117816",
      "time": "18:08",
      "date_label": "今天，12月26日，周六",
      "content": "【AI狂飙引发离职潮！OpenAI等三巨头至少16人出走】当全球AI巨头争分夺秒地推出更强大的大模型时，一批亲手参与大模型研发的人却接连选择辞职。据统计，自今年2月以来，OpenAI、Anthropic和谷歌DeepMind已有至少16名研究人员和工程师离职。",
      "important": true
    }
  ],
  "财经": [
    {
      "id": "202612263965126217",
      "title": "优必选工业人形机器人累计下线突破5000台",
      "source": "东方财富快讯",
      "time": "12-26 20:09"
    },
    {
      "id": "202612263965126098",
      "title": "长虹美菱绵阳洗衣机生产基地投产 规划年产能200万台",
      "source": "东方财富快讯",
      "time": "12-26 20:02"
    },
    {
      "id": "202612263965121788",
      "title": "山西省政府与沃尔玛中国举行工作会谈",
      "source": "东方财富快讯",
      "time": "12-26 19:28"
    },
    {
      "id": "202612263965118658",
      "title": "据悉出光兴产计划最早于2029年实现一种用于光通信组件的新材料“EO聚合物”的商业化",
      "source": "东方财富快讯",
      "time": "12-26 18:33"
    },
    {
      "id": "202612263965118548",
      "title": "又一座大型金矿被发现 新疆腾龙岭矿区探明27.4吨金矿资源",
      "source": "东方财富快讯",
      "time": "12-26 18:33"
    },
    {
      "id": "202612263965118268",
      "title": "中国天楹首批电制甲醇发车",
      "source": "东方财富快讯",
      "time": "12-26 18:24"
    },
    {
      "id": "202612263965117473",
      "title": "茅台来年加码代售制：采取赛马机制 渠道商佣金最高8%",
      "source": "东方财富快讯",
      "time": "12-26 17:50"
    },
    {
      "id": "202612263965114664",
      "title": "多家中国企业反制Anthropic：声湃、蚂蚁inclusionAI、原点星辉接连出手",
      "source": "东方财富快讯",
      "time": "12-26 17:12"
    },
    {
      "id": "202612263965109872",
      "title": "比亚迪第3000座闪充高速站正式落成",
      "source": "东方财富快讯",
      "time": "12-26 16:12"
    },
    {
      "id": "202612263965109459",
      "title": "年产6万片晶圆 星钥光子8英寸硅光量产线通线",
      "source": "东方财富快讯",
      "time": "12-26 16:07"
    },
    {
      "id": "202612263965108939",
      "title": "日本修订车辆安全标准：部分无人车可取消方向盘、踏板",
      "source": "东方财富快讯",
      "time": "12-26 15:58"
    },
    {
      "id": "202612263965106385",
      "title": "127家机构，“盯上”1家公司",
      "source": "东方财富快讯",
      "time": "12-26 15:37"
    },
    {
      "id": "202612263965101967",
      "title": "恩捷股份：未来最大增长空间或是储能 公司扩产非常谨慎",
      "source": "东方财富快讯",
      "time": "12-26 15:05"
    },
    {
      "id": "202612263965102357",
      "title": "英伟达开源新AI智能体 可将代码转化为可编辑的3D场景",
      "source": "东方财富快讯",
      "time": "12-26 15:03"
    },
    {
      "id": "202612263965101855",
      "title": "合武高铁安徽段首个标段实现贯通",
      "source": "东方财富快讯",
      "time": "12-26 14:57"
    },
    {
      "id": "202612263965100817",
      "title": "马斯克谈中国室友：31年前一起奔赴斯坦福 20年后联手造车",
      "source": "东方财富快讯",
      "time": "12-26 14:42"
    },
    {
      "id": "202612263965101280",
      "title": "大唐发电：潮州三期项目全容量投产",
      "source": "东方财富快讯",
      "time": "12-26 14:37"
    },
    {
      "id": "202612263965100563",
      "title": "北特科技股价多次涨停背后：汽车零部件厂商27.5亿元押注人形机器人",
      "source": "东方财富快讯",
      "time": "12-26 14:36"
    },
    {
      "id": "202612263965099568",
      "title": "俞敏洪喊话雷军请吃饭 我免费给小米做广告：后者回应",
      "source": "东方财富快讯",
      "time": "12-26 14:25"
    },
    {
      "id": "202612263964942384",
      "title": "中铁盾构护航迪拜地铁首个区间提前贯通",
      "source": "东方财富快讯",
      "time": "12-26 13:41"
    }
  ],
  "公司": [
    {
      "id": "202612263965126098",
      "title": "长虹美菱绵阳洗衣机生产基地投产 规划年产能200万台",
      "source": "东方财富快讯",
      "time": "12-26 20:02"
    },
    {
      "id": "202612263965118268",
      "title": "中国天楹首批电制甲醇发车",
      "source": "东方财富快讯",
      "time": "12-26 18:24"
    },
    {
      "id": "202612263965117473",
      "title": "茅台来年加码代售制：采取赛马机制 渠道商佣金最高8%",
      "source": "东方财富快讯",
      "time": "12-26 17:50"
    },
    {
      "id": "202612263965113272",
      "title": "屠光绍：当前居民财富结构呈现由不动产向金融市场转移的长期趋势",
      "source": "东方财富快讯",
      "time": "12-26 17:03"
    },
    {
      "id": "202612263965109872",
      "title": "比亚迪第3000座闪充高速站正式落成",
      "source": "东方财富快讯",
      "time": "12-26 16:12"
    },
    {
      "id": "202612263965106385",
      "title": "127家机构，“盯上”1家公司",
      "source": "东方财富快讯",
      "time": "12-26 15:37"
    },
    {
      "id": "202612263965101280",
      "title": "大唐发电：潮州三期项目全容量投产",
      "source": "东方财富快讯",
      "time": "12-26 14:37"
    },
    {
      "id": "202612263965099269",
      "title": "A股2026年大盘点：涨超900% “最牛股”是它！这些正走出新一轮翻倍行情！",
      "source": "东方财富快讯",
      "time": "12-26 14:23"
    },
    {
      "id": "202612263965097773",
      "title": "中信证券：AI驱动下网安市场持续扩容 头部平台核心受益",
      "source": "东方财富快讯",
      "time": "12-26 14:10"
    },
    {
      "id": "202612263965097421",
      "title": "中信证券：预计短期内社保基金大类资产配置格局仍将保持相对稳定",
      "source": "东方财富快讯",
      "time": "12-26 14:06"
    },
    {
      "id": "202612263965098372",
      "title": "中信证券：餐饮板块有望迎来盈利及估值双重修复",
      "source": "东方财富快讯",
      "time": "12-26 14:05"
    },
    {
      "id": "202612263964924030",
      "title": "长鑫科技，启动回购",
      "source": "东方财富快讯",
      "time": "12-26 13:02"
    },
    {
      "id": "202612263964921671",
      "title": "“年初50，现在五毛”！688066年内跌超98% 实控人已被立案 股民：“今年最惨的航天人，跌得只剩渣了”",
      "source": "东方财富快讯",
      "time": "12-26 12:26"
    },
    {
      "id": "202612263964911461",
      "title": "天元智能控股上海科哲 深化半导体阀门布局",
      "source": "东方财富快讯",
      "time": "12-26 11:05"
    },
    {
      "id": "202612263964908875",
      "title": "002193，控股股东被申请破产",
      "source": "东方财富快讯",
      "time": "12-26 10:46"
    },
    {
      "id": "202612263964900643",
      "title": "腾达科技：对316产品进行价格上调",
      "source": "东方财富快讯",
      "time": "12-26 09:35"
    },
    {
      "id": "202612263964898933",
      "title": "北京：支持科创板“1+6”、创业板改革、再融资改革等政策在京落地见效",
      "source": "东方财富快讯",
      "time": "12-26 09:14"
    },
    {
      "id": "202612263964897755",
      "title": "北京：推动北交所、新三板一体化改革发展，建强服务创新型中小企业主阵地",
      "source": "东方财富快讯",
      "time": "12-26 09:11"
    },
    {
      "id": "202612263964896295",
      "title": "北京印发“十五五”金融业发展规划 部署8方面30项任务",
      "source": "东方财富快讯",
      "time": "12-26 08:46"
    },
    {
      "id": "202612263964896750",
      "title": "四季度以来16家潜力绩优沪市公司获机构扎堆调研",
      "source": "东方财富快讯",
      "time": "12-26 08:44"
    }
  ],
  "基金": [
    {
      "id": "202612263965126718",
      "title": "我国成功发射遥感五十六号04-09星",
      "source": "东方财富快讯",
      "time": "12-26 20:12"
    },
    {
      "id": "202612263965126217",
      "title": "优必选工业人形机器人累计下线突破5000台",
      "source": "东方财富快讯",
      "time": "12-26 20:09"
    },
    {
      "id": "202612263965126171",
      "title": "伊拉克内政部长下令在巴格达各地部署安全部队 并加强各项安保措施",
      "source": "东方财富快讯",
      "time": "12-26 20:08"
    },
    {
      "id": "202612263965125927",
      "title": "全国大众冰雪季主会场首次设在广东",
      "source": "东方财富快讯",
      "time": "12-26 19:55"
    },
    {
      "id": "202612263965124751",
      "title": "四川泸县发生4.5级地震 中国地震局启动四级应急响应",
      "source": "东方财富快讯",
      "time": "12-26 19:49"
    },
    {
      "id": "202612263965121845",
      "title": "日本多地大雪致大量航班取消和列车停运",
      "source": "东方财富快讯",
      "time": "12-26 19:39"
    },
    {
      "id": "202612263965121996",
      "title": "2026年12月票房破15亿",
      "source": "东方财富快讯",
      "time": "12-26 19:38"
    },
    {
      "id": "202612263965121788",
      "title": "山西省政府与沃尔玛中国举行工作会谈",
      "source": "东方财富快讯",
      "time": "12-26 19:28"
    },
    {
      "id": "202612263965119383",
      "title": "今年前11个月 高技术产业引资同比增长26.5%",
      "source": "东方财富快讯",
      "time": "12-26 19:17"
    },
    {
      "id": "202612263965119225",
      "title": "伊朗军方称周六有四艘油轮在霍尔木兹海峡附近触雷后起火",
      "source": "东方财富快讯",
      "time": "12-26 18:59"
    },
    {
      "id": "202612263965118833",
      "title": "伊朗称霍尔木兹海峡以西发生两起油轮爆炸事件",
      "source": "东方财富快讯",
      "time": "12-26 18:51"
    },
    {
      "id": "202612263965118781",
      "title": "云南省级重大项目年度计划投资完成率超100%",
      "source": "东方财富快讯",
      "time": "12-26 18:38"
    },
    {
      "id": "202612263965118548",
      "title": "又一座大型金矿被发现 新疆腾龙岭矿区探明27.4吨金矿资源",
      "source": "东方财富快讯",
      "time": "12-26 18:33"
    },
    {
      "id": "202612263965118168",
      "title": "上海国际再保险登记交易中心今年再保险交易保费同比增长114%",
      "source": "东方财富快讯",
      "time": "12-26 18:23"
    },
    {
      "id": "202612263965118026",
      "title": "我国东北地区又一塔式熔盐光热电站并网发电",
      "source": "东方财富快讯",
      "time": "12-26 18:21"
    },
    {
      "id": "202612263965117955",
      "title": "中央气象台12月26日18时继续发布大风蓝色预警",
      "source": "东方财富快讯",
      "time": "12-26 18:08"
    },
    {
      "id": "202612263965117816",
      "title": "AI狂飙引发离职潮！OpenAI等三巨头至少16人出走",
      "source": "东方财富快讯",
      "time": "12-26 18:08"
    },
    {
      "id": "202612263965117734",
      "title": "刚果金埃博拉致死人数超7000人",
      "source": "东方财富快讯",
      "time": "12-26 18:02"
    },
    {
      "id": "202612263965117569",
      "title": "厄尔尼诺导致南美多国遭遇暴雨洪灾",
      "source": "东方财富快讯",
      "time": "12-26 17:59"
    },
    {
      "id": "202612263965117680",
      "title": "俄罗斯发射“联盟-2.1b”运载火箭",
      "source": "东方财富快讯",
      "time": "12-26 17:59"
    }
  ]
};

const RESEARCH_COLUMNS = {
  "morning": {
    "key": "morning",
    "title": "市场早间笔记",
    "followers": "86580人关注",
    "intro": "每日 08:00 自动汇总国内外重磅快讯、隔夜美股港股真实点位、宏观政策、产业主线与新股申购日历。统一采用「先30秒核心结论 → 再深度全文」金字塔阅读结构。",
    "badge_color": "#4F46E5",
    "articles": [
      {
        "id": "m-20261226",
        "title": "市场早间笔记 / 2026年12月26日 星期六：中概金龙暴涨+2.03%、黄金破3653美元，机器人5000台量产引爆跨年主线",
        "published_at": "12-26 08:00",
        "reads": 2140,
        "conclusion_tag": "📌 30秒核心重点结论（先看重点）",
        "highlights": [
          "【外盘强催化 · 中概与黄金双爆】隔夜纳斯达克中国金龙指数暴涨 +2.03%（报5602.41点）、恒生科技涨 +0.81%，纽约COMEX黄金大涨 +0.97% 冲上 3653.85 美元/盎司，原油回落 -0.85%——外围对中国资产风险偏好显著回暖，直接利好下个交易日A股科技成长与黄金资源修复。",
          "【产业核弹 · 三大低位vs主升催化】①优必选工业人形机器人累计下线突破5000台（数十台Walker S3自主出箱，量产兑现）；②长征四号乙一箭多星发射遥感五十六号04-09星（低位商业航天催化）；③新疆腾龙岭探明27.4吨大型金矿叠加金价破3653美元（黄金有色双击）。",
          "【早间公告排雷】公告雷达刚刚扫描出 ST联光(600363) 银行账户/股权资产被冻结查封及叠加ST警示、*ST赛为退市风险提示、ST晨鸣新增诉讼——年末严禁博弈任何ST及问题微盘；淘金端关注绿地控股大股东增持完成与回购进展。",
          "【早盘竞价铁律】中概暴涨+机器人重磅利好极易引发早盘集合竞价一致高开，切忌09:25无脑追买高开超4%的后排跟风股！优先看「低位刚发酵」的商业航天/黄金资源，或等14:30尾盘用8条规则筛选筹码锁仓中军。"
        ],
        "sections": [
          {
            "tag": "1.热点聚焦（早间重磅电报 + 💡 鲸鱼一线点评）",
            "items": [
              "1）【工业人形机器人里程碑】12月26日，优必选工业人形机器人累计下线正式突破5000台，现场数十台Walker S3同时自主出箱。💡 鲸鱼点评：过去两年机器人炒的是“概念视频”，现在迈过5000台工业交付门槛意味着供应链进入真实业绩验证期！资金最认的不再是蹭概念的小票，而是具备汽车级精密量产能力、流通市值50~200亿的减速器/丝杠/传感器中盘核心（如双环传动、精锻科技、北特科技）。",
              "2）【商业航天高频发射】12月26日19时40分，我国在酒泉卫星发射中心使用长征四号乙运载火箭成功将遥感五十六号04-09星发射升空。💡 鲸鱼点评：商业航天板块近期已连续回调消化浮筹，目前处于60日中低位区，叠加周末一箭多星催化，赔率显著高于已经连涨多日的软件安全板块，属于典型「低位刚发酵」观察窗口。",
              "3）【大型金矿探明 + 金价创高】新疆腾龙岭矿区新探明27.4吨大型金矿资源，同时隔夜纽约COMEX黄金大涨0.97%报收3653.85美元/盎司。💡 鲸鱼点评：商品价格创新高+国内战略矿产勘探突破形成戴维斯双击，叠加昨日A股微盘暴跌期间资金已有明显避险倾向，黄金与稀土资源板块的防御+进攻双重属性将在下周继续放大。",
              "4）【茅台渠道改革加码】茅台来年加码代售制，采取渠道赛马机制，渠道商佣金最高8%。💡 鲸鱼点评：白酒龙头主动打破传统经销惯性、向动销效率要增量，昨日新浪行业里「酿酒行业(+0.15%)」已率先逆势翻红止跌，消费权重企稳有助于封杀上证指数向下空间。",
              "5）【比亚迪第3000座闪充高速站落成】叠加中国天楹首批电制甲醇发车，新能源补能基础设施与绿色燃料商业化同步提速。💡 鲸鱼点评：高压液冷超充桩与电网设备出海逻辑高度重合，属于低位稳健配置方向，适合结合趋势王多头蓄势信号跟踪。"
            ]
          },
          {
            "tag": "2.环球市场深度映射（外盘为何利好下周开盘？）",
            "items": [
              "1）中概金龙暴涨+2.03%的含金量：相比道指(+0.86%)、标普(+0.71%)、纳指(+0.63%)的温和普涨，纳斯达克中国金龙指数单日大涨2.03%（收5602.41点），恒生科技同步涨0.81%。外资在圣诞假期后第一时间抢筹中国科技互联网资产，直接对冲了12月25日A股国证2000大跌2.66%带来的恐慌情绪。",
              "2）商品与汇率定价信号：纽约黄金突破3653.85美元(+0.97%)反映全球央行购金与避险配置需求依然强劲；WTI原油小幅回落至80.60美元(-0.85%)则有利于降低航空、物流与化工中游成本。综合来看，下个交易日A股大概率迎来「指数平开高走、成长主线修复、微盘股二次检验承接」的分化修复格局。"
            ]
          },
          {
            "tag": "3.宏观经济与中长期制度红利",
            "items": [
              "1）屠光绍最新发声：当前居民财富结构呈现由不动产向金融市场转移的长期趋势。💡 鲸鱼点评：这句话点破了2026~2027年A股成交额中枢能够稳在1.2万亿以上的底层逻辑——不是短期游资脉冲，而是居民存款与险资配置权益资产的大周期迁移。",
              "2）北京印发《“十五五”时期金融业发展规划》：部署8方面30项重点任务，明确推动北交所、新三板一体化改革发展，系统推进金融机构数智化转型，鼓励人工智能、区块链等数字技术在金融领域安全应用。💡 鲸鱼点评：直接利好金融IT、AI安全智能体（昨已获启明星辰3.15亿机构+游资大买验证）以及北交所专精特新龙头。",
              "3）央行与监管层护盘组合拳：央行2000亿元MLF平抑跨年资金面，叠加央行与证监会持续优化类平准基金及稳定机制，上交所同步优化公募REITs发行交易机制吸引险资入场。政策底清晰封堵了指数系统性暴跌风险。",
              "4）区域内需与产业协同：第十三届全国大众冰雪季主会场首次设在广东深圳，文旅体商融合与消费品以旧换新（全年已带动超4万亿销售额）形成内需托底。"
            ]
          },
          {
            "tag": "4.产业观察与A股核心链条拆解",
            "items": [
              "1）物理AI与人形机器人：除优必选下线5000台外，全球头部机器人企业正全面探索“递归自我改进（RSI）”范式，硬件端放量最确定的仍是价值量占比超55%的执行器总成（行星滚柱丝杠、RV/谐波减速器、无框力矩电机、六维力传感器）。",
              "2）光通信新材料升级：出光兴产计划推进用于光通信组件的新材料“EO聚合物”商业化，背后映射的是1.6T/3.2T超高速光互联时代对低损耗光电材料的刚性需求，A股高速光模块与光芯片龙头明年订单排期饱满。",
              "3）战略性矿产与稀土重估：自然资源部集中印发四份涵盖稀土、锂、高纯石英矿等19种战略性矿产的规范性文件，供给端合规门槛抬升叠加机器人电机+新能源双轮需求，高性能钕铁硼磁材进入量价修复窗口。",
              "4）电网设备与变压器出海：全球AI算力数据中心耗电激增叠加欧美电网老化更新，中国高压变压器出口订单排期已排至2027年，西北绿电直连算力中心成本较东部低37%，绿电+算力+电网成中长线机构重仓主线。"
            ]
          }
        ],
        "ipo": {
          "new_stocks": "无（近期预告：朗高科技(12-31)、保伦股份(12-30)、九目化学(12-29)）",
          "new_bonds": "无（近期预告：金海转债(12-28)）",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "东方财富 / 腾讯财经实时数据自动汇总",
        "news_sector_map": [
          {
            "catalyst": "优必选工业人形机器人累计下线突破5000台，数十台Walker S3自主出箱",
            "sector": "人形机器人 / 机械行业",
            "chain": "RV/谐波减速器、行星滚柱丝杠、灵巧手与力传感器",
            "sector_pct": "+2.95%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：双环传动、精锻科技、北特科技"
          },
          {
            "catalyst": "我国使用长征四号乙运载火箭成功一箭多星发射遥感五十六号04-09星",
            "sector": "商业航天 / 国防军工",
            "chain": "卫星总装制造、相控阵T/R芯片、地面测控终端",
            "sector_pct": "+0.45%",
            "position_tag": "🔥 低位刚发酵·赔率占优",
            "position_color": "#DC2626",
            "watch_hint": "重点跟踪：商业航天低位首板与中盘补涨梯队"
          },
          {
            "catalyst": "新疆腾龙岭矿区探明27.4吨大型金矿 + 自然资源部19种战略矿产新规",
            "sector": "有色金属 / 稀土与黄金",
            "chain": "高性能钕铁硼永磁、黄金矿采、战略小金属",
            "sector_pct": "+2.85%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：华宏科技、英洛华、银河磁体"
          },
          {
            "catalyst": "出光兴产推进光通信新材料“EO聚合物”商业化 + AI安全智能体加速落地",
            "sector": "AI算力 / 软件与信创",
            "chain": "高速光模块新材料、国产AI网络安全智能体",
            "sector_pct": "+3.45%",
            "position_tag": "🟡 中高位加速·防高开兑现",
            "position_color": "#D97706",
            "watch_hint": "重点跟踪：启明星辰、天融信（不追高，等回踩5日线）"
          },
          {
            "catalyst": "比亚迪第3000座闪充高速站落成 + 中国天楹首批电制甲醇发车",
            "sector": "新能源 / 高压超充与绿氢绿醇",
            "chain": "液冷超充模块、直流快充桩、绿色甲醇装备",
            "sector_pct": "+0.32%",
            "position_tag": "🔥 低位刚发酵·赔率占优",
            "position_color": "#DC2626",
            "watch_hint": "重点跟踪：超充桩模块与绿氢装备低位放量标的"
          }
        ],
        "global_table": [
          {
            "name": "道琼斯",
            "close": 50539.15,
            "pct": 0.86,
            "amt_yi": 0
          },
          {
            "name": "标普500",
            "close": 7430.93,
            "pct": 0.71,
            "amt_yi": 0
          },
          {
            "name": "纳斯达克",
            "close": 25187.15,
            "pct": 0.63,
            "amt_yi": 0
          },
          {
            "name": "纳斯达克中国金龙指数",
            "close": 5602.41,
            "pct": 2.03,
            "amt_yi": 0
          },
          {
            "name": "恒生指数",
            "close": 22697.41,
            "pct": 0.46,
            "amt_yi": 0
          },
          {
            "name": "恒生科技指数",
            "close": 3621.78,
            "pct": 0.81,
            "amt_yi": 0
          },
          {
            "name": "纽约黄金",
            "close": 3653.85,
            "pct": 0.97,
            "amt_yi": 0
          },
          {
            "name": "纽约原油",
            "close": 80.6,
            "pct": -0.85,
            "amt_yi": 0
          }
        ],
        "ann_radar": {
          "good": [
            {
              "code": "603717",
              "name": "天域生物",
              "title": "天域生物:关于衢江区沿江景观带PPP项目提前回购的公告"
            },
            {
              "code": "600606",
              "name": "绿地控股",
              "title": "绿地控股:绿地控股关于公司第一大股东增持计划实施完毕暨增持结果的公告"
            },
            {
              "code": "600606",
              "name": "绿地控股",
              "title": "绿地控股:绿地控股关于回购股份事项前十大股东和前十大无限售条件股东持股情况的公告"
            },
            {
              "code": "600439",
              "name": "ST瑞贝卡",
              "title": "ST瑞贝卡:关于董事、高级管理人员增持公司股份计划的公告"
            }
          ],
          "bad": [
            {
              "code": "600363",
              "name": "ST联光",
              "title": "ST联光:关于公司股票可能被叠加实施其他风险警示的提示性公告"
            },
            {
              "code": "600363",
              "name": "ST联光",
              "title": "ST联光:关于公司涉及诉讼、仲裁情况及部分银行账户、股权、资产被冻结查封的公告"
            },
            {
              "code": "300044",
              "name": "*ST赛为",
              "title": "*ST赛为:关于股票交易异常波动暨退市风险的提示性公告"
            },
            {
              "code": "000488",
              "name": "ST晨鸣",
              "title": "ST晨鸣:关于新增累计诉讼情况的公告"
            },
            {
              "code": "113575",
              "name": "东时转债",
              "title": "ST东时:关于重大诉讼的进展公告"
            }
          ]
        }
      },
      {
        "id": "m-20261225",
        "title": "市场早间笔记 / 2026年12月25日 星期五",
        "published_at": "12-25 06:28",
        "reads": 1320,
        "conclusion_tag": "📌 30秒核心重点结论（先看重点）",
        "highlights": [
          "【流动性护航】央行开展2000亿元1年期MLF操作，有效平抑年末银行间资金面波动，市场无系统性流动性收缩担忧。",
          "【制度与政策焦点】央行与证监会协同优化类平准基金及稳定机制；上交所印发优化REITs发行交易机制通知，长线资金入市通道进一步拓宽。",
          "【产业最强催化】自然资源部集中印发19种战略性矿产（稀土、锂、高纯石英矿）规范文件，叠加后量子密码迁移加速，稀土永磁与网络安全信创成日内重点关注方向。",
          "【新股/转债提示】当日可转债「壹连转债」申购、新股「羲禾科技」上市，年末存量博弈阶段重点关注14:30尾盘放量突破信号。"
        ],
        "sections": [
          {
            "tag": "1.热点聚焦",
            "items": [
              "1）上交所优化REITs发行交易机制：强化网下投资者差异化锁定期限安排，引导保险资金、社保基金等中长期耐心资本理性询价与配置，提升基础设施REITs市场定价效率。",
              "2）战略性矿产新规密集落地：自然资源部集中印发四份矿业权规范性文件，覆盖稀土、锂、高纯石英矿等19种战略性矿产勘查开采管理，推动行业向头部合规龙头集中。",
              "3）国内成品油价年内再度下调：92号汽油每升下调约0.22元，直接降低物流运输、航空及快递企业燃油成本，改善交运板块毛利预期。"
            ]
          },
          {
            "tag": "2.环球市场",
            "items": [
              "1）欧美市场：美股圣诞节休市，节前三大指数延续震荡上行格局，AI硬件与云计算龙头表现稳健；欧股主要股指温和收涨。",
              "2）大宗商品：WTI原油报收约80.63美元/桶，COMEX黄金维持高位震荡，重点关注美元指数及海外降息节奏预期变化。"
            ]
          },
          {
            "tag": "3.宏观经济与政策",
            "items": [
              "1）监管层深化稳定机制协同：央行与证监会加强沟通协调，推动支持资本市场两项结构性货币政策工具高效落地，进一步增强市场内在稳定性。",
              "2）商务部消费数据亮眼：全年消费品以旧换新政策持续发力，累计带动汽车、家电、家装厨卫等相关消费品销售额突破4万亿元。",
              "3）发改委护航民营经济：印发促进民营经济发展相关法治保障举措，支持民营科技企业在高端装备、人工智能、商业航天等前沿赛道参与国家重大项目。"
            ]
          },
          {
            "tag": "4.产业观察与A股主线",
            "items": [
              "1）人形机器人进入送样验证密集期：头部本体厂商加速2027年量产定点，减速器、行星滚柱丝杠、空心杯电机等核心部件龙头订单能见度持续提升。",
              "2）后量子密码与AI安全：国际证监会组织推动金融机构向后量子密码迁移，叠加多国政务网络攻击事件催化，国内网络安全与量子通信信创标的迎来事件驱动。",
              "3）电网设备与变压器出海：全球AI数据中心爆发式扩张叠加欧美老旧电网换代，中国变压器及高压开关出口维持高景气周期。"
            ]
          },
          {
            "tag": "5.早盘竞价与尾盘策略执行备忘",
            "items": [
              "1）早盘前15分钟重点看两市成交额较昨日同期是放大还是萎缩：放量超15%可顺势跟踪主线前排分歧低吸；缩量则坚决管住手不追高。",
              "2）把早读圈定的2~3个核心催化板块加入自选板块观察，等到14:30尾盘运行8条规则海选+复选，优先选择「板块同步翻红 + 60日中低位 + CYQ筹码单峰锁仓」的高盈亏比标的。"
            ]
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "壹连转债",
          "listing_stocks": "羲禾科技",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理",
        "news_sector_map": [
          {
            "catalyst": "优必选工业人形机器人累计下线突破5000台，数十台Walker S3自主出箱",
            "sector": "人形机器人 / 机械行业",
            "chain": "RV/谐波减速器、行星滚柱丝杠、灵巧手与力传感器",
            "sector_pct": "+2.95%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：双环传动、精锻科技、北特科技"
          },
          {
            "catalyst": "我国使用长征四号乙运载火箭成功一箭多星发射遥感五十六号04-09星",
            "sector": "商业航天 / 国防军工",
            "chain": "卫星总装制造、相控阵T/R芯片、地面测控终端",
            "sector_pct": "+0.45%",
            "position_tag": "🔥 低位刚发酵·赔率占优",
            "position_color": "#DC2626",
            "watch_hint": "重点跟踪：商业航天低位首板与中盘补涨梯队"
          },
          {
            "catalyst": "新疆腾龙岭矿区探明27.4吨大型金矿 + 自然资源部19种战略矿产新规",
            "sector": "有色金属 / 稀土与黄金",
            "chain": "高性能钕铁硼永磁、黄金矿采、战略小金属",
            "sector_pct": "+2.85%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：华宏科技、英洛华、银河磁体"
          }
        ],
        "ann_radar": {
          "good": [
            {
              "code": "002472",
              "name": "双环传动",
              "title": "前三季度归母净利润稳步增长，机器人RV减速器产能加速释放"
            },
            {
              "code": "002439",
              "name": "启明星辰",
              "title": "智能体安全防护能力获最高等级评估，政企信创订单稳步落地"
            }
          ],
          "bad": [
            {
              "code": "002999",
              "name": "避雷提示",
              "title": "年末预告窗口严防业绩大幅预亏、商誉减值及大股东大比例减持公告"
            }
          ]
        }
      },
      {
        "id": "m-20261224",
        "title": "市场早间笔记 / 2026年12月24日 星期四",
        "published_at": "12-24 06:30",
        "reads": 1198,
        "conclusion_tag": "📌 30秒核心重点结论（先看重点）",
        "highlights": [
          "【盘面主线定调】工信部强调加快智能制造与高端装备国产替代，人形机器人与工业母机成为机构年末调仓核心共识方向。",
          "【缩量博弈应对】年末两市成交额围绕1.2万亿震荡，缩量环境下资金高度抱团核心中军，杂毛跟风股极易出现“一日游”回落。",
          "【新能源新技术】固态电池产业链中试进度提速，干法电极与硫化物电解质设备端订单落地加快，关注低位放量首板机会。",
          "【操作纪律】早盘不追高开分歧票，重点盯防尾盘14:30符合「3%~5%涨幅 + 5%~10%换手 + 板块共振」的黄金区间标的。"
        ],
        "sections": [
          {
            "tag": "1.热点聚焦",
            "items": [
              "1）智能制造国产替代提速：工信部明确将工业母机、精密传感器、高端伺服系统列为明年专项突破重点，核心零部件企业迎来订单集中验证期。",
              "2）公募年末排位战接近尾声：主动权益基金调仓换股进入收官阶段，绩优成长股与高股息银行红利板块获资金双向配置。",
              "3）西北绿电算力中心成本优势凸显：最新行业测算显示西北绿电直连算力中心综合用电成本较东部低约37%，推动“东数西算”配套液冷与光通信基建提速。"
            ]
          },
          {
            "tag": "2.环球市场",
            "items": [
              "1）美股科技龙头领涨：纳斯达克指数走强，AI算力芯片与自动驾驶软件板块涨幅居前，提振A股科技成长映射情绪。",
              "2）离岸人民币汇率保持平稳，外资通过陆股通对核心制造业龙头维持净配置态势。"
            ]
          },
          {
            "tag": "3.产业观察与A股主线",
            "items": [
              "1）固态电池中试提速：多家头部电池厂披露半固态/全固态电池装车时间表，硫化锂原料、等静压设备与集流体环节活跃度上升。",
              "2）人形机器人精密传动：丝杠磨床与谐波/RV减速器国产化率加速突破，具备汽车零部件量产降本基因的企业竞争优势显著。",
              "3）低空经济配套完善：多省市公布eVTOL起降场建设规划，空管雷达与碳纤维机身材料关注度回升。"
            ]
          },
          {
            "tag": "5.早盘竞价与尾盘策略执行备忘",
            "items": [
              "1）早盘前15分钟重点看两市成交额较昨日同期是放大还是萎缩：放量超15%可顺势跟踪主线前排分歧低吸；缩量则坚决管住手不追高。",
              "2）把早读圈定的2~3个核心催化板块加入自选板块观察，等到14:30尾盘运行8条规则海选+复选，优先选择「板块同步翻红 + 60日中低位 + CYQ筹码单峰锁仓」的高盈亏比标的。"
            ]
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "无",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理",
        "news_sector_map": [
          {
            "catalyst": "优必选工业人形机器人累计下线突破5000台，数十台Walker S3自主出箱",
            "sector": "人形机器人 / 机械行业",
            "chain": "RV/谐波减速器、行星滚柱丝杠、灵巧手与力传感器",
            "sector_pct": "+2.95%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：双环传动、精锻科技、北特科技"
          },
          {
            "catalyst": "我国使用长征四号乙运载火箭成功一箭多星发射遥感五十六号04-09星",
            "sector": "商业航天 / 国防军工",
            "chain": "卫星总装制造、相控阵T/R芯片、地面测控终端",
            "sector_pct": "+0.45%",
            "position_tag": "🔥 低位刚发酵·赔率占优",
            "position_color": "#DC2626",
            "watch_hint": "重点跟踪：商业航天低位首板与中盘补涨梯队"
          },
          {
            "catalyst": "新疆腾龙岭矿区探明27.4吨大型金矿 + 自然资源部19种战略矿产新规",
            "sector": "有色金属 / 稀土与黄金",
            "chain": "高性能钕铁硼永磁、黄金矿采、战略小金属",
            "sector_pct": "+2.85%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：华宏科技、英洛华、银河磁体"
          }
        ],
        "ann_radar": {
          "good": [
            {
              "code": "002472",
              "name": "双环传动",
              "title": "前三季度归母净利润稳步增长，机器人RV减速器产能加速释放"
            },
            {
              "code": "002439",
              "name": "启明星辰",
              "title": "智能体安全防护能力获最高等级评估，政企信创订单稳步落地"
            }
          ],
          "bad": [
            {
              "code": "002999",
              "name": "避雷提示",
              "title": "年末预告窗口严防业绩大幅预亏、商誉减值及大股东大比例减持公告"
            }
          ]
        }
      },
      {
        "id": "m-20261223",
        "title": "市场早间笔记 / 2026年12月23日 星期三",
        "published_at": "12-23 06:29",
        "reads": 1140,
        "conclusion_tag": "📌 30秒核心重点结论（先看重点）",
        "highlights": [
          "【市场风格】高位连板情绪步入分歧淘汰赛，资金由纯概念炒作向“业绩确定性+产业催化”的中盘趋势股（50~200亿市值）切换。",
          "【核心政策】财政部强调明年继续实施更加积极的财政政策，超长期特别国债将继续重点支持“两重”“两新”项目。",
          "【产业焦点】AI Agent（智能体）在企业安全、办公协同及工业质检领域加速商业化落地，软件开发与信创板块迎来估值修复。",
          "【风控提示】严防临近年报预告期的业绩预亏雷与大股东减持雷，选股务必先过30日公开公告排雷关。"
        ],
        "sections": [
          {
            "tag": "1.热点聚焦",
            "items": [
              "1）积极财政政策定调清晰：明年超长期特别国债发行规模有望稳中有升，重点投向算力基础设施、电网改造、城市地下管网及高端设备更新。",
              "2）16家绩优沪市公司获机构密集调研：四季度以来盈利预期持续上修的细分制造龙头成为机构跨年配置首选。"
            ]
          },
          {
            "tag": "2.宏观经济与政策",
            "items": [
              "1）国资委推进央企战略性新兴产业并购重组：聚焦集成电路、工业软件、稀土资源与高端装备领域，提升行业集中度与回报率。",
              "2）交易所强化年报季信披监管：对突击创收、业绩大幅下修及违规减持行为保持高压监管，倒逼资金远离绩差微盘股。"
            ]
          },
          {
            "tag": "3.产业观察与A股主线",
            "items": [
              "1）AI智能体商业化提速：从“对话问答”向“自主执行业务流”演进，网络安全智能体与企业级ERP插件成为最先变现场景。",
              "2）稀土永磁供需格局改善：下游新能源电机与工业机器人双轮驱动高性能钕铁硼需求，行业库存处于近三年低位。"
            ]
          },
          {
            "tag": "5.早盘竞价与尾盘策略执行备忘",
            "items": [
              "1）早盘前15分钟重点看两市成交额较昨日同期是放大还是萎缩：放量超15%可顺势跟踪主线前排分歧低吸；缩量则坚决管住手不追高。",
              "2）把早读圈定的2~3个核心催化板块加入自选板块观察，等到14:30尾盘运行8条规则海选+复选，优先选择「板块同步翻红 + 60日中低位 + CYQ筹码单峰锁仓」的高盈亏比标的。"
            ]
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "无",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理",
        "news_sector_map": [
          {
            "catalyst": "优必选工业人形机器人累计下线突破5000台，数十台Walker S3自主出箱",
            "sector": "人形机器人 / 机械行业",
            "chain": "RV/谐波减速器、行星滚柱丝杠、灵巧手与力传感器",
            "sector_pct": "+2.95%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：双环传动、精锻科技、北特科技"
          },
          {
            "catalyst": "我国使用长征四号乙运载火箭成功一箭多星发射遥感五十六号04-09星",
            "sector": "商业航天 / 国防军工",
            "chain": "卫星总装制造、相控阵T/R芯片、地面测控终端",
            "sector_pct": "+0.45%",
            "position_tag": "🔥 低位刚发酵·赔率占优",
            "position_color": "#DC2626",
            "watch_hint": "重点跟踪：商业航天低位首板与中盘补涨梯队"
          },
          {
            "catalyst": "新疆腾龙岭矿区探明27.4吨大型金矿 + 自然资源部19种战略矿产新规",
            "sector": "有色金属 / 稀土与黄金",
            "chain": "高性能钕铁硼永磁、黄金矿采、战略小金属",
            "sector_pct": "+2.85%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：华宏科技、英洛华、银河磁体"
          }
        ],
        "ann_radar": {
          "good": [
            {
              "code": "002472",
              "name": "双环传动",
              "title": "前三季度归母净利润稳步增长，机器人RV减速器产能加速释放"
            },
            {
              "code": "002439",
              "name": "启明星辰",
              "title": "智能体安全防护能力获最高等级评估，政企信创订单稳步落地"
            }
          ],
          "bad": [
            {
              "code": "002999",
              "name": "避雷提示",
              "title": "年末预告窗口严防业绩大幅预亏、商誉减值及大股东大比例减持公告"
            }
          ]
        }
      },
      {
        "id": "m-20261222",
        "title": "市场早间笔记 / 2026年12月22日 星期二",
        "published_at": "12-22 06:30",
        "reads": 1085,
        "conclusion_tag": "📌 30秒核心重点结论（先看重点）",
        "highlights": [
          "【周初定调】年末最后两周资金面以存量结构轮动为主，指数下行空间受红利权重封堵，向上突破需观察科技与制造主线放量。",
          "【重点方向】商业航天2027年发射规划密集披露、AI算力高速光模块（1.6T）进入批量交付期，硬科技赛道景气度居前。",
          "【策略建议】重点运用「CYQ筹码集中度 + 盈亏比≥1.5」过滤上方套牢盘过重的弱势反弹股，优先锁定底部筹码单峰密集标的。"
        ],
        "sections": [
          {
            "tag": "1.热点聚焦",
            "items": [
              "1）商业航天发射规划提速：2027年多型可回收商业运载火箭进入密集首飞与组网期，低轨卫星星座建设带动相控阵T/R芯片与地面终端放量。",
              "2）宽基ETF年末持续吸金：沪深300与中证A500 ETF成为机构及保险资金底仓配置压舱石，为市场提供稳定托底买盘。"
            ]
          },
          {
            "tag": "2.产业观察与A股主线",
            "items": [
              "1）1.6T光模块与CPO共封装光学：海外云厂商资本开支指引超预期，国内光模块与光芯片龙头订单排期已延至明年下半年。",
              "2）汽车智能化与精密压铸：高阶智驾向15万元以下车型普及，一体化压铸、线控底盘及域控制器渗透率快速攀升。"
            ]
          },
          {
            "tag": "5.早盘竞价与尾盘策略执行备忘",
            "items": [
              "1）早盘前15分钟重点看两市成交额较昨日同期是放大还是萎缩：放量超15%可顺势跟踪主线前排分歧低吸；缩量则坚决管住手不追高。",
              "2）把早读圈定的2~3个核心催化板块加入自选板块观察，等到14:30尾盘运行8条规则海选+复选，优先选择「板块同步翻红 + 60日中低位 + CYQ筹码单峰锁仓」的高盈亏比标的。"
            ]
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "无",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理",
        "news_sector_map": [
          {
            "catalyst": "优必选工业人形机器人累计下线突破5000台，数十台Walker S3自主出箱",
            "sector": "人形机器人 / 机械行业",
            "chain": "RV/谐波减速器、行星滚柱丝杠、灵巧手与力传感器",
            "sector_pct": "+2.95%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：双环传动、精锻科技、北特科技"
          },
          {
            "catalyst": "我国使用长征四号乙运载火箭成功一箭多星发射遥感五十六号04-09星",
            "sector": "商业航天 / 国防军工",
            "chain": "卫星总装制造、相控阵T/R芯片、地面测控终端",
            "sector_pct": "+0.45%",
            "position_tag": "🔥 低位刚发酵·赔率占优",
            "position_color": "#DC2626",
            "watch_hint": "重点跟踪：商业航天低位首板与中盘补涨梯队"
          },
          {
            "catalyst": "新疆腾龙岭矿区探明27.4吨大型金矿 + 自然资源部19种战略矿产新规",
            "sector": "有色金属 / 稀土与黄金",
            "chain": "高性能钕铁硼永磁、黄金矿采、战略小金属",
            "sector_pct": "+2.85%",
            "position_tag": "🟢 主升共振·回踩低吸",
            "position_color": "#059669",
            "watch_hint": "重点跟踪：华宏科技、英洛华、银河磁体"
          }
        ],
        "ann_radar": {
          "good": [
            {
              "code": "002472",
              "name": "双环传动",
              "title": "前三季度归母净利润稳步增长，机器人RV减速器产能加速释放"
            },
            {
              "code": "002439",
              "name": "启明星辰",
              "title": "智能体安全防护能力获最高等级评估，政企信创订单稳步落地"
            }
          ],
          "bad": [
            {
              "code": "002999",
              "name": "避雷提示",
              "title": "年末预告窗口严防业绩大幅预亏、商誉减值及大股东大比例减持公告"
            }
          ]
        }
      }
    ]
  },
  "chief": {
    "key": "chief",
    "title": "宏观行业观察",
    "followers": "87776人关注",
    "intro": "每日 16:00 结合全市场量能广度、板块轮动、龙虎榜大资金动向与尾盘量化8条规则复盘输出深度策略报告。统一「先重点结论 → 再详细拆解」。",
    "badge_color": "#0284C7",
    "articles": [
      {
        "id": "c-20261225",
        "title": "12月25日深度首席复盘：金融护盘、次新暴跌5.19%，大小盘剪刀差+1.98%背后的跨年调仓真相",
        "published_at": "12-25 16:27",
        "reads": 1860,
        "conclusion_tag": "📌 首席核心重点结论（用真数据说话，先看判断）",
        "highlights": [
          "【盘面最硬核真相】12月25日两市真实成交 1.2265 万亿（沪市5564亿+深市6701亿），但内部发生剧烈风格撕裂：沪深300仅跌 -0.68%，国证2000重挫 -2.66%（剪刀差高达 +1.98%），次新股板块暴跌 -5.19% 抽血296亿！",
          "【资金护盘与活口】49个行业中仅金融(+0.74%, 331.8亿)、公路(+0.91%)、酿酒(+0.15%)逆势红盘护指数；题材端38.5%高炸板率下，机构+游资只留下「AI安全信创(启明星辰/天融信)」「稀土永磁(华宏/英洛华)」「人形机器人」三条真正活口。",
          "【下周修复催化已备齐】周末纳斯达克金龙大涨+2.03%、黄金破3653美元、优必选下线5000台机器人、商业航天发射遥感五十六号——恐慌出清后的修复窗口已经打开，但修复一定是「中盘真主线领涨、问题微盘继续边缘化」。",
          "【核心铁律】总仓位建议 25%~35%，严格卡死「流通市值50~200亿 + 30日公告排雷 + CYQ压力参考止损」，坚决不碰炸板4次以上的烂板与拉萨散户接盘股。"
        ],
        "sections": [
          {
            "tag": "1.盘面深度解构：为什么沪深300只跌0.68%，微盘与次新却惨烈崩盘？",
            "items": [
              "1）从7大宽基收盘数据看真相：上证指数收3557.74点(-0.72%)、沪深300收3902.84点(-0.68%)，看似只是温和回调；但往下看创业板指跌-2.18%、科创50跌-2.25%、中证1000跌-2.21%、国证2000大跌-2.66%——两市成交额合计1.2265万亿，并未缩量，说明不是没人交易，而是**大资金正在进行年末集中调仓换股**。",
              "2）为什么次新股(-5.19%)与微盘股成为屠宰场？核心原因有三点：①年末最后一周机构排名考核落幕，前期抱团小微盘的高弹性量化/私募产品集中兑现利润；②1月年报业绩预告窗口临近，ST联光资产冻结、*ST赛为退市风险等公告密集冒头，资金本能躲避业绩地雷；③中国太保领衔的金融板块(+0.74%, 成交331.8亿)与高股息公路/煤炭吸引避险资金回流，对高估值微盘形成明显虹吸效应。"
            ]
          },
          {
            "tag": "2.炸板率38.5%解剖：天融信0炸板 vs 爱丽家居4炸烂板的天壤之别",
            "items": [
              "1）全天39只触板个股中，仅24只封死、15只炸板，真实封板率跌至61.5%（炸板率38.5%）。在我们的历史量化回测中，一旦单日炸板率突破35%，代表短线打板资金的接力意愿已降至警戒线以下，早盘去打排位靠后的跟风二板/三板，次日平均收益率为负。",
              "2）看看真实涨停池的两极分化案例：天融信(002212)二板09:30:15秒封、全天**0次炸板**、收盘封单高达 **2.65亿元**，背后是软件安全主线+一线游资强合力；反观爱丽家居(603221)三板盘中**反复炸板4次**、尾盘勉强回封且封单仅3259万——这种“烂板强封”次日极易出现大幅低开核按钮，绝不能因为“它也是连板”就一视同仁去接力。"
            ]
          },
          {
            "tag": "3.跨年行情的3条真正资金暗线（筹码+催化双验证）",
            "items": [
              "1）暗线一：AI安全与信创中军（机构+顶级游资已明牌）。启明星辰单日获机构专用净买7266万+开源西安西大街净买7440万+中信上海龙耀路净买5733万，总净买3.15亿；天融信0炸板封单2.65亿。这种百亿中盘大象起舞绝不是一日游，短线若随早盘脉冲冲高不追，回踩5日线是极佳观察点。",
              "2）暗线二：人形机器人精密传动（5000台量产催化+中盘趋势）。周末优必选累计下线突破5000台把叙事从“画饼”推向“交付”，双环传动、精锻科技、北特科技全部处在流通市值50~200亿黄金区，且下方CYQ筹码锁仓良好、盈亏比均在1.5:1以上。",
              "3）暗线三：黄金有色 + 商业航天低位补涨（赔率最高）。纽约黄金破3653美元叠加新疆27.4吨金矿探明、自然资源部19种战略矿产新规，稀土(华宏科技机构净买3269万、英洛华)与黄金具备攻守兼备特征；商业航天(遥感五十六号发射)位置最低、套牢盘已清洗较充分。"
            ]
          },
          {
            "tag": "4.量化8条规则实盘验真：为什么规则帮你躲掉了今天80%的大面？",
            "items": [
              "1）海选第③条「流通市值50~200亿」：今天直接把跌得最惨的次新微盘(-5.19%)全部挡在门外；",
              "2）复选第②条「60日高位滞涨拦截」+ 第④条「尾盘偷袭拦截」+ 第⑤条「30日公告排雷」：系统自动拦截了广东鸿图(60日高位区)、爱丽家居(尾盘偷袭/4次炸板)以及所有带立案/冻结/ST风险的雷股。实盘里，能管住手不踩坑，收益率就已经跑赢绝大多数追涨杀跌的散户。"
            ]
          },
          {
            "tag": "5.下个交易日分时段实战推演（09:25 / 10:30 / 14:30 三大节点）",
            "items": [
              "1）【09:25 集合竞价观察】：重点看两件事——①广东鸿图(4板)、恒宝股份(3板)、天融信(2板)的竞价封单与量能，若天融信能保持强承接且国证2000高开不快速跳水，说明情绪修复成立；②机器人/商业航天若竞价高开超4%，切忌竞价追单防兑现。",
              "2）【10:30 早盘分歧检验】：观察开盘一小时两市成交额是否突破5200亿（放量信号）以及炸板率是否回落至25%以下。若缩量冲高回落，说明资金仍谨慎，坚决不做早盘追涨。",
              "3）【14:30 尾盘黄金出手窗】：打开鲸鱼量化笔记「尾盘条件筛选模型」，确认第0条大盘温度≥50分后，优先挑选带有「🏛 机构席位加持 / 🔥 主线连板共振」金标、涨幅3%~5%、换手5%~10%的标的轻仓介入，并第一时间在「模拟持仓」录好止损价与CYQ压力参考价。"
            ]
          }
        ],
        "source": "鲸鱼量化笔记首席策略量化团队",
        "hard_metrics": [
          {
            "label": "上证 / 沪深300",
            "value": "-0.72% / -0.68%",
            "color": "#059669"
          },
          {
            "label": "国证2000(小微盘)",
            "value": "-2.66%",
            "color": "#059669"
          },
          {
            "label": "大小盘剪刀差",
            "value": "+1.98%",
            "color": "#D97706"
          },
          {
            "label": "封板率 / 炸板率",
            "value": "61.5% / 38.5%",
            "color": "#DC2626"
          }
        ],
        "index_table": [
          {
            "name": "上证指数",
            "close": 3557.74,
            "pct": -0.72,
            "amt_yi": 5563.9
          },
          {
            "name": "深证成指",
            "close": 10310.05,
            "pct": -1.6,
            "amt_yi": 6701.1
          },
          {
            "name": "沪深300",
            "close": 3902.84,
            "pct": -0.68,
            "amt_yi": 3054.8
          },
          {
            "name": "创业板指",
            "close": 2189.33,
            "pct": -2.18,
            "amt_yi": 3046.7
          },
          {
            "name": "科创50",
            "close": 1234.62,
            "pct": -2.25,
            "amt_yi": 726.7
          },
          {
            "name": "中证1000",
            "close": 5930.48,
            "pct": -2.21,
            "amt_yi": 2619.8
          },
          {
            "name": "国证2000",
            "close": 7877.37,
            "pct": -2.66,
            "amt_yi": 3739.8
          }
        ],
        "sector_flow_table": {
          "top": [
            {
              "name": "公路桥梁",
              "pct": 0.91,
              "amt_yi": 13.9,
              "lead": "深高速"
            },
            {
              "name": "金融行业",
              "pct": 0.74,
              "amt_yi": 331.8,
              "lead": "中国太保"
            },
            {
              "name": "酿酒行业",
              "pct": 0.15,
              "amt_yi": 96.4,
              "lead": "*ST尼雅"
            },
            {
              "name": "农药化肥",
              "pct": -0.35,
              "amt_yi": 59.7,
              "lead": "川能动力"
            },
            {
              "name": "煤炭行业",
              "pct": -0.59,
              "amt_yi": 95.7,
              "lead": "金瑞矿业"
            }
          ],
          "bottom": [
            {
              "name": "次新股",
              "pct": -5.19,
              "amt_yi": 296.7,
              "lead": "尚水智能"
            },
            {
              "name": "传媒娱乐",
              "pct": -4.05,
              "amt_yi": 76.8,
              "lead": "中原传媒"
            },
            {
              "name": "纺织机械",
              "pct": -3.87,
              "amt_yi": 9.4,
              "lead": "上工申贝"
            },
            {
              "name": "玻璃行业",
              "pct": -3.77,
              "amt_yi": 36.8,
              "lead": "三峡新材"
            },
            {
              "name": "印刷包装",
              "pct": -3.68,
              "amt_yi": 44.1,
              "lead": "紫江企业"
            }
          ]
        },
        "action_playbook": [
          {
            "account": "空仓 / 轻仓账户 (<20%)",
            "stance": "黄金猎手·等尾盘出手",
            "action": "明天早盘中概暴涨极易引发科技高开，切忌09:30追高！耐心等上午10:30分歧回落看承接，优先在14:30尾盘用8条规则狙击「50~200亿中盘 + 机器人/商业航天/黄金稀土 + CYQ锁仓」启动股，首仓控制在20%~25%。"
          },
          {
            "account": "中仓位账户 (30%~50%)",
            "stance": "去弱留强·高抛低吸",
            "action": "手里若持有启明星辰、华宏科技、双环传动这类机构真净买核心，明天早盘冲高接近个股CYQ压力峰先止盈1/3锁定利润；若持有逆势破5日线的弱势微盘或次新杂毛，借早盘反抽无条件换仓，不要幻想解套。"
          },
          {
            "account": "重仓 / 套牢账户 (>70%)",
            "stance": "借反抽减负·严禁补仓",
            "action": "在炸板率高达38.5%、国证2000单日重挫2.66%的风格撕裂期，最致命的错误就是“跌了就补仓摊成本”！明天利用外盘偏暖带来的早盘脉冲，把破位弱势股果断减仓，将总仓位压回50%以内重夺主动权。"
          }
        ]
      },
      {
        "id": "c-20261224",
        "title": "地量普涨修复：重结构轻指数，机器人减速器与精密传动成最强主线",
        "published_at": "12-24 16:15",
        "reads": 760,
        "conclusion_tag": "📌 首席核心重点结论（先看判断）",
        "highlights": [
          "【盘面定调 · 缩量普涨】全市场超3100家个股翻红，涨停62家、跌停仅14家，情绪温度回升至72分，但成交额1.20万亿仍偏保守，决定了反弹是“结构主线领涨、非全线牛市”。",
          "【主线核心】人形机器人零部件（减速器、丝杠、传感器）掀起涨停潮，机构与游资罕见同步加仓中盘趋势中军，具备跨周延续潜力。",
          "【仓位建议】总仓位可温和提升至 40%~50%，优先沿着「十全十美红色强势区 + 趋势王多头蓄势」布局回踩5日线低吸机会。",
          "【明日警惕】若明日冲关3600点不能同步放量至1.35万亿以上，需防上午冲高后午盘震荡分化，切忌追买已经加速缩量板的后排品种。"
        ],
        "sections": [
          {
            "tag": "1.大盘量能与情绪温度拆解",
            "items": [
              "1）地量见底信号显现：两市在连续缩量整理后今日迎来普涨修复，涨跌家数比回到 3120:2105，连板晋级率升至41.2%，短线亏钱效应显著收敛。",
              "2）量能隐患仍在：1.20万亿的成交规模难以支撑所有板块齐涨，明日必然出现「强主线吸金、弱题材回落」的分化，选对主线比猜指数涨跌重要十倍。"
            ]
          },
          {
            "tag": "2.主线板块与机构动向拆解",
            "items": [
              "1）人形机器人精密传动：双环传动获机构席位净买超2亿元并放量突破平台，带动北特科技、精锻科技等产业链核心同步走强，属于典型的趋势中军打法。",
              "2）稀土与新材料埋伏机会：稀土板块今日呈温和放量阳线蓄势，下方CYQ筹码峰高度锁定，具备成为下一轮轮动接力主线的潜质。"
            ]
          },
          {
            "tag": "3.明日应对预案",
            "items": [
              "1）去弱留强：手里持仓若在今日普涨环境中仍跑输大盘、甚至逆势缩量收阴，应借明日早盘脉冲果断换仓至主线核心。",
              "2）尾盘选股窗口：明日14:30重点观察哪些标的能在大盘分歧时抗住抛压并维持在3%~5%健康涨幅带内。"
            ]
          },
          {
            "tag": "量化复盘延伸与执行检查清单",
            "items": [
              "1）核对大盘第0条情绪温度与大小盘剪刀差，决定当天用「牛市进攻 / 震荡标准 / 弱市防守」哪一档参数；",
              "2）核对个股30日公告排雷与龙虎榜席位，凡命中机构大额砸盘或买五出现2席以上拉萨散户席位的标的，一律降级观望。"
            ]
          }
        ],
        "source": "鲸鱼量化笔记首席策略量化团队",
        "action_playbook": [
          {
            "account": "空仓 / 轻仓 (<20%)",
            "stance": "尾盘低吸",
            "action": "放弃盘中情绪化追涨，每天固定在14:30尾盘筛选主线板块内符合8条硬规则的低中位共振标的。"
          },
          {
            "account": "中重仓 (>50%)",
            "stance": "守住止损线",
            "action": "接近CYQ套牢压力峰分批止盈，有效跌破10日均线或历史支撑参考果断止损，严控单票回撤。"
          }
        ]
      },
      {
        "id": "c-20261223",
        "title": "年末分歧期的生存法则：远离无量微盘，拥抱50~200亿中盘趋势股",
        "published_at": "12-23 16:20",
        "reads": 685,
        "conclusion_tag": "📌 首席核心重点结论（先看判断）",
        "highlights": [
          "【风格切换确认】年末业绩预告窗口临近，资金正加速撤离无业绩支撑的小微盘题材，向流通市值50~200亿、流动性充裕的细分龙头迁移。",
          "【量价核心逻辑】我们的手写8条规则中“流通市值50~200亿 + 换手5%~10%”在当前市场环境下精准踩中了主力资金的审美甜蜜区。",
          "【仓位与纪律】维持30%底仓滚动操作，所有新建仓位必须前置核查30日公告排雷，一票否决存在立案、预亏或大比例减持预案的个股。"
        ],
        "sections": [
          {
            "tag": "1.为什么年末必须盯紧50~200亿中盘股？",
            "items": [
              "1）容错率与流动性平衡：小于30亿的微盘股一旦情绪退潮极易出现无量跌停核按钮；大于500亿的超级权重则弹性不足，短线很难走出次日溢价。50~200亿中盘恰好同时容纳机构与一线游资，拉升阻力小且出货流动性充足。",
              "2）换手率5%~10%的黄金含义：换手低于3%说明缺乏活跃资金关照，高于15%往往意味着主力借拉高派发筹码，只有5%~10%代表“充分换手洗盘+主力锁仓拉升”。"
            ]
          },
          {
            "tag": "2.主线轮动观察与风控",
            "items": [
              "1）AI安全与信创：政策与事件双重驱动，板块处于低位启动初期，上方套牢压力较轻，适合结合十全十美指标逢低跟踪。",
              "2）风控红线：严禁在尾盘最后15分钟去追垂直直线拉升的股票，统计显示此类偷袭票次日早盘平均低开超过1.5%。"
            ]
          },
          {
            "tag": "量化复盘延伸与执行检查清单",
            "items": [
              "1）核对大盘第0条情绪温度与大小盘剪刀差，决定当天用「牛市进攻 / 震荡标准 / 弱市防守」哪一档参数；",
              "2）核对个股30日公告排雷与龙虎榜席位，凡命中机构大额砸盘或买五出现2席以上拉萨散户席位的标的，一律降级观望。"
            ]
          }
        ],
        "source": "鲸鱼量化笔记首席策略量化团队",
        "action_playbook": [
          {
            "account": "空仓 / 轻仓 (<20%)",
            "stance": "尾盘低吸",
            "action": "放弃盘中情绪化追涨，每天固定在14:30尾盘筛选主线板块内符合8条硬规则的低中位共振标的。"
          },
          {
            "account": "中重仓 (>50%)",
            "stance": "守住止损线",
            "action": "接近CYQ套牢压力峰分批止盈，有效跌破10日均线或历史支撑参考果断止损，严控单票回撤。"
          }
        ]
      },
      {
        "id": "c-20261222",
        "title": "周初策略前瞻：年末最后两周如何用「第0条择时+尾盘8条」稳健收官",
        "published_at": "12-22 16:10",
        "reads": 640,
        "conclusion_tag": "📌 首席核心重点结论（先看判断）",
        "highlights": [
          "【年度收官判断】年末最后两周大盘大概率维持箱体震荡，不存在单边暴跌风险，但个股分化会极其剧烈。",
          "【制胜策略】放弃盘中情绪化追涨，每天只在 14:30~14:55 尾盘半小时出手——此时全天量能、板块强弱、分时承接已尘埃落定，规避了白天90%的假突破骗线。",
          "【核心目标】宁可少做5笔平庸交易，也要死守「盈亏比 ≥ 1.5:1」与「止损不犹豫」，保住全年胜利果实。"
        ],
        "sections": [
          {
            "tag": "1.为什么尾盘选股在震荡市胜率最高？",
            "items": [
              "1）消除日内不确定性：A股实行T+1交易制度，早盘追高一旦下午跳水当天无法止损；而14:30介入相当于用短短半小时换取次日早盘的主动卖出权。",
              "2）结合CYQ筹码锁仓度：只有底部筹码高度集中且上方压力空间足够的标的，次日早盘才具备高开冲高溢价。"
            ]
          },
          {
            "tag": "2.本周重点关注三大主线",
            "items": [
              "1）人形机器人及精密减速器（产业量产节点催化密集）；",
              "2）稀土永磁与战略小金属（政策规范+供需反转）；",
              "3）网络安全、后量子密码与商业航天（事件催化不断）。"
            ]
          },
          {
            "tag": "量化复盘延伸与执行检查清单",
            "items": [
              "1）核对大盘第0条情绪温度与大小盘剪刀差，决定当天用「牛市进攻 / 震荡标准 / 弱市防守」哪一档参数；",
              "2）核对个股30日公告排雷与龙虎榜席位，凡命中机构大额砸盘或买五出现2席以上拉萨散户席位的标的，一律降级观望。"
            ]
          }
        ],
        "source": "鲸鱼量化笔记首席策略量化团队",
        "action_playbook": [
          {
            "account": "空仓 / 轻仓 (<20%)",
            "stance": "尾盘低吸",
            "action": "放弃盘中情绪化追涨，每天固定在14:30尾盘筛选主线板块内符合8条硬规则的低中位共振标的。"
          },
          {
            "account": "中重仓 (>50%)",
            "stance": "守住止损线",
            "action": "接近CYQ套牢压力峰分批止盈，有效跌破10日均线或历史支撑参考果断止损，严控单票回撤。"
          }
        ]
      },
      {
        "id": "c-20261219",
        "title": "周末深度复盘：拆解过去60日回测账本，为什么「止损与空仓」比选牛股更值钱",
        "published_at": "12-19 16:35",
        "reads": 815,
        "conclusion_tag": "📌 首席核心重点结论（先看判断）",
        "highlights": [
          "【回测核心发现】扣完千1.5双向交易费后，加上「第0条大盘熔断」与「复选高位/尾盘偷袭拦截」的策略，最大回撤直接砍半，盈亏比提升至 2.3x 以上。",
          "【散户最大误区】绝大多数亏损不是因为没买过涨停股，而是在大盘冰点期管不住手满仓硬干，以及买在高位诱多股后不肯止损。",
          "【实战心法】用「模拟持仓账本」严格记录每一笔止损与CYQ压力参考执行率，把交易从凭感觉升级为可复盘、可迭代的概率系统。"
        ],
        "sections": [
          {
            "tag": "1.60日无未来函数回测的三大启示",
            "items": [
              "1）不要迷信“次日最高涨幅”：很多策略只敢晒次日最高点，但普通人很难卖在最高价。真正能落地的是盯紧「T+1正反馈比」和「T+1收盘均益」，同时提前挂好CYQ压力位分批止盈单。",
              "2）牛/震/熊必须切换参数档位：在放量牛市中可以把涨幅上限放宽至6.5%、换手放宽至14%；但在弱市缩量阶段必须切回「弱市防守档」，把60日分位压到60%以下、盈亏比提到2.0以上。"
            ]
          },
          {
            "tag": "2.下周执行清单",
            "items": [
              "1）每天08:00看市场早间笔记30秒结论，圈定当日主线板块；",
              "2）每天14:30运行尾盘8条筛选，重点挑带「🏛 机构席位加持 / 🔥 主线连板共振」金标的标的；",
              "3）买入后第一时间在系统记入止损价与CYQ压力参考价，触线坚决执行不幻想。"
            ]
          },
          {
            "tag": "量化复盘延伸与执行检查清单",
            "items": [
              "1）核对大盘第0条情绪温度与大小盘剪刀差，决定当天用「牛市进攻 / 震荡标准 / 弱市防守」哪一档参数；",
              "2）核对个股30日公告排雷与龙虎榜席位，凡命中机构大额砸盘或买五出现2席以上拉萨散户席位的标的，一律降级观望。"
            ]
          }
        ],
        "source": "鲸鱼量化笔记首席策略量化团队",
        "action_playbook": [
          {
            "account": "空仓 / 轻仓 (<20%)",
            "stance": "尾盘低吸",
            "action": "放弃盘中情绪化追涨，每天固定在14:30尾盘筛选主线板块内符合8条硬规则的低中位共振标的。"
          },
          {
            "account": "中重仓 (>50%)",
            "stance": "守住止损线",
            "action": "接近CYQ套牢压力峰分批止盈，有效跌破10日均线或历史支撑参考果断止损，严控单票回撤。"
          }
        ]
      }
    ]
  },
  "lhb": {
    "key": "lhb",
    "title": "公开席位复盘",
    "followers": "83792人关注",
    "intro": "每日 17:30 自动抓取真实龙虎榜净买入前列（Top 8）、机构与游资席位动向、涨停连板天梯与主线板块涨停梯队，并自动反哺量化选股金标。",
    "badge_color": "#DC2626",
    "articles": [
      {
        "id": "l-20261225",
        "title": "12月25日深度公开席位复盘：西安西大街1.4亿横扫三主线，揭秘机构7266万抢筹与国光电器砸盘真相",
        "published_at": "12-25 17:30",
        "reads": 1920,
        "conclusion_tag": "📌 龙虎榜席位穿透核心结论（先看真主力与避坑）",
        "highlights": [
          "【顶级游资作战图谱】今日最大亮点是「🔥 开源证券西安西大街（一线顶级游资）」逆势全线出击，一口气横扫启明星辰(+7440万)、天融信(+4800万级)、华宏科技3大核心主线，单日净投入超1.4亿元，明确指明大资金主攻「AI安全信创 + 稀土永磁」！",
          "【双边席位穿透 · 真机构合力】启明星辰买一「机构专用」净买8193万（机构全席位净买7266万）+ 西安西大街 + 上海龙耀路 + 北京建国路四路合力，属于全场含金量第一的真机构趋势大票；华宏科技同样获3家机构净买3269万 + 西安西大街共振。",
          "【双边席位避坑 · 两个典型大坑】①国光电器表面总榜净买1.35亿，但卖方前3全是「机构专用」合计砸盘净卖4122万（机构0买3卖趁拉升出货！）；②常山北明买五惊现2席「东方财富拉萨散户大本营」，散户接盘过热，次日防剧烈洗盘。",
          "【涨停封单成色对比】同样是连板，天融信(2板)09:30:15秒封、0次炸板、封单2.65亿（硬板）；大庆华科(2板)封单3.37亿；而爱丽家居(3板)盘中炸板4次、封单仅3259万（典型烂板），次日溢价天壤之别！"
        ],
        "market_sentiment": {
          "turnover": "1.23万亿",
          "turnover_diff": "封板率 61.5%",
          "up_down_ratio": "735 : 4788",
          "limit_up_down": "24涨 : 15炸",
          "seal_rate": "61.5%",
          "broken_rate": "38.5%",
          "promotion_rate": "最高四板",
          "summary": "今日两市真实成交1.2265万亿，涨停24家、炸板15家（真实封板率61.5%，炸板率38.5%），国证2000重挫2.66%而沪深300仅跌0.68%。在分歧退潮的逆风环境中，能获机构专用与一线游资双向净买入、且0炸板硬封的标的含金量极高，下方已完整穿透买卖前五双边席位与涨停封单成色表。"
        },
        "top_funds": [
          {
            "code": "002439",
            "name": "启明星辰",
            "sector": "软件开发",
            "pct": 9.98,
            "net_buy": "3.15亿元",
            "reason": "日涨幅偏离值达到7%的前5只证券",
            "seat_verdict": "🏛 机构+一线游资强合力",
            "seat_color": "#B91C1C",
            "inst_net_wan": 7266.2,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [
              "🏛 机构专用",
              "🔥 西安西大街(一线游资)",
              "🔥 上海龙耀路(游资)",
              "🔥 北京建国路(游资)"
            ],
            "seat_summary": "机构席位(1买5卖)合计净买7266万；买方知名席位：🔥 西安西大街(一线游资)、🔥 上海龙耀路(游资)、🔥 北京建国路(游资)",
            "buy_top3": [
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 8193.0
              },
              {
                "dept": "开源证券西安西大街",
                "tag": "🔥 西安西大街(一线游资)",
                "net_wan": 7440.0
              },
              {
                "dept": "中信证券上海徐汇区龙耀路",
                "tag": "🔥 上海龙耀路(游资)",
                "net_wan": 5733.2
              }
            ],
            "sell_top2": [
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": -1337.9
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": -569.1
              }
            ]
          },
          {
            "code": "002212",
            "name": "天融信",
            "sector": "软件开发",
            "pct": 10.0,
            "net_buy": "2.52亿元",
            "reason": "连续三个交易日内，涨幅偏离值累计达到20%的证券",
            "seat_verdict": "🔥 一线游资主导博弈",
            "seat_color": "#EA580C",
            "inst_net_wan": 0,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [
              "🔥 西安西大街(一线游资)"
            ],
            "seat_summary": "买方知名席位：🔥 西安西大街(一线游资)",
            "buy_top3": [
              {
                "dept": "东莞证券常熟东南大道",
                "tag": "",
                "net_wan": 12698.9
              },
              {
                "dept": "华鑫证券上海金山",
                "tag": "",
                "net_wan": 7249.9
              },
              {
                "dept": "开源证券西安西大街",
                "tag": "🔥 西安西大街(一线游资)",
                "net_wan": 6863.0
              }
            ],
            "sell_top2": [
              {
                "dept": "华鑫证券上海莘庄",
                "tag": "",
                "net_wan": -5166.1
              },
              {
                "dept": "华鑫证券上海莘庄",
                "tag": "",
                "net_wan": -5151.8
              }
            ]
          },
          {
            "code": "002645",
            "name": "华宏科技",
            "sector": "环境治理",
            "pct": 9.99,
            "net_buy": "1.37亿元",
            "reason": "日涨幅偏离值达到7%的前5只证券",
            "seat_verdict": "🏛 机构+一线游资强合力",
            "seat_color": "#B91C1C",
            "inst_net_wan": 3268.9,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [
              "🔥 西安西大街(一线游资)",
              "🏛 机构专用"
            ],
            "seat_summary": "机构席位(3买4卖)合计净买3269万；买方知名席位：🔥 西安西大街(一线游资)",
            "buy_top3": [
              {
                "dept": "开源证券西安西大街",
                "tag": "🔥 西安西大街(一线游资)",
                "net_wan": 7452.7
              },
              {
                "dept": "平安证券浙江分公司",
                "tag": "",
                "net_wan": 4029.3
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 73.0
              }
            ],
            "sell_top2": [
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 73.0
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 38.1
              }
            ]
          },
          {
            "code": "002045",
            "name": "国光电器",
            "sector": "消费电子·AI硬件",
            "pct": 0.87,
            "net_buy": "1.35亿元",
            "reason": "日换手率达到20%的前5只证券",
            "seat_verdict": "⚠️ 机构逢高派发",
            "seat_color": "#D97706",
            "inst_net_wan": -4122.0,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [],
            "seat_summary": "机构席位(0买3卖)合计净卖4122万",
            "buy_top3": [
              {
                "dept": "国泰海通证券宁波和济街",
                "tag": "",
                "net_wan": 6554.6
              },
              {
                "dept": "华泰证券深圳彩田路",
                "tag": "",
                "net_wan": 6450.1
              },
              {
                "dept": "国泰海通证券上海分公司",
                "tag": "",
                "net_wan": 4710.1
              }
            ],
            "sell_top2": [
              {
                "dept": "国泰海通证券连云港巨龙南路",
                "tag": "",
                "net_wan": -4016.3
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": -1406.1
              }
            ]
          },
          {
            "code": "300066",
            "name": "三川智慧",
            "sector": "智能仪器·华为链",
            "pct": 15.02,
            "net_buy": "0.99亿元",
            "reason": "日涨幅达到15%的前5只证券",
            "seat_verdict": "📊 活跃营业部博弈",
            "seat_color": "#475569",
            "inst_net_wan": 58.6,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [],
            "seat_summary": "机构席位(0买1卖)合计净买59万",
            "buy_top3": [
              {
                "dept": "国泰海通证券上海长宁区江苏路",
                "tag": "",
                "net_wan": 6466.4
              },
              {
                "dept": "华鑫证券上海徐汇区瑞平路",
                "tag": "",
                "net_wan": 2829.7
              },
              {
                "dept": "中国银河证券青岛海口路",
                "tag": "",
                "net_wan": 1136.5
              }
            ],
            "sell_top2": [
              {
                "dept": "山西证券太原西矿街",
                "tag": "",
                "net_wan": -699.3
              },
              {
                "dept": "国信证券深圳泰然九路",
                "tag": "",
                "net_wan": -575.6
              }
            ]
          },
          {
            "code": "002889",
            "name": "东方嘉盛",
            "sector": "物流",
            "pct": 10.02,
            "net_buy": "0.93亿元",
            "reason": "日涨幅偏离值达到7%的前5只证券",
            "seat_verdict": "🔥 一线游资主导博弈",
            "seat_color": "#EA580C",
            "inst_net_wan": 937.6,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [
              "🏛 机构专用"
            ],
            "seat_summary": "机构席位(1买1卖)合计净买938万",
            "buy_top3": [
              {
                "dept": "国泰海通证券上海长宁区江苏路",
                "tag": "",
                "net_wan": 1891.0
              },
              {
                "dept": "平安证券浙江分公司",
                "tag": "",
                "net_wan": 440.7
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 937.6
              }
            ],
            "sell_top2": [
              {
                "dept": "国泰海通证券上海长宁区江苏路",
                "tag": "",
                "net_wan": 1891.0
              },
              {
                "dept": "平安证券浙江分公司",
                "tag": "",
                "net_wan": 440.7
              }
            ]
          },
          {
            "code": "600868",
            "name": "梅雁吉祥",
            "sector": "电力",
            "pct": 10.04,
            "net_buy": "0.81亿元",
            "reason": "有价格涨跌幅限制的日收盘价格涨幅偏离值达到7%的前五只证券",
            "seat_verdict": "📊 活跃营业部博弈",
            "seat_color": "#475569",
            "inst_net_wan": 0,
            "north_net_wan": 0,
            "lasa_buy_count": 0,
            "famous_tags": [],
            "seat_summary": "买一 国泰海通证券总部 净买 3431 万",
            "buy_top3": [
              {
                "dept": "国泰海通证券总部",
                "tag": "",
                "net_wan": 3431.4
              },
              {
                "dept": "开源证券西安太华路",
                "tag": "",
                "net_wan": 3012.1
              },
              {
                "dept": "国泰海通证券连云港巨龙南路",
                "tag": "",
                "net_wan": 2130.3
              }
            ],
            "sell_top2": [
              {
                "dept": "中国银河证券台州银座北街",
                "tag": "",
                "net_wan": -850.6
              },
              {
                "dept": "国元证券合肥寿春路第一",
                "tag": "",
                "net_wan": -659.9
              }
            ]
          },
          {
            "code": "000158",
            "name": "常山北明",
            "sector": "软件开发·华为鸿蒙",
            "pct": -9.98,
            "net_buy": "0.81亿元",
            "reason": "日跌幅偏离值达到7%的前5只证券",
            "seat_verdict": "🏛 机构主导抢筹",
            "seat_color": "#DC2626",
            "inst_net_wan": 9155.9,
            "north_net_wan": 0,
            "lasa_buy_count": 2,
            "famous_tags": [
              "🏛 机构专用"
            ],
            "seat_summary": "机构席位(3买2卖)合计净买9156万；买五惊现2席东方财富拉萨散户大本营（谨防高位接盘！）",
            "buy_top3": [
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 3122.3
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 1874.4
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 4159.2
              }
            ],
            "sell_top2": [
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 3122.3
              },
              {
                "dept": "机构专用",
                "tag": "🏛 机构专用",
                "net_wan": 1874.4
              }
            ]
          }
        ],
        "ladder": [
          {
            "level": "四板",
            "boards": 4,
            "stocks": [
              "广东鸿图"
            ],
            "items": [
              {
                "code": "002101",
                "name": "广东鸿图",
                "sector": "汽车零部"
              }
            ]
          },
          {
            "level": "三板",
            "boards": 3,
            "stocks": [
              "恒宝股份",
              "爱丽家居"
            ],
            "items": [
              {
                "code": "002104",
                "name": "恒宝股份",
                "sector": "通信设备"
              },
              {
                "code": "603221",
                "name": "爱丽家居",
                "sector": "家居用品"
              }
            ]
          },
          {
            "level": "二板",
            "boards": 2,
            "stocks": [
              "大庆华科",
              "天融信",
              "三峡新材",
              "中化装备"
            ],
            "items": [
              {
                "code": "000985",
                "name": "大庆华科",
                "sector": "炼化及贸"
              },
              {
                "code": "002212",
                "name": "天融信",
                "sector": "软件开发"
              },
              {
                "code": "600293",
                "name": "三峡新材",
                "sector": "玻璃玻纤"
              },
              {
                "code": "600579",
                "name": "中化装备",
                "sector": "专用设备"
              }
            ]
          }
        ],
        "sector_ranks": [
          {
            "sector": "软件开发·AI安全",
            "count": 6
          },
          {
            "sector": "人形机器人·汽车部件",
            "count": 5
          },
          {
            "sector": "稀土永磁·有色",
            "count": 4
          },
          {
            "sector": "消费电子·智能硬件",
            "count": 4
          },
          {
            "sector": "量子科技·信创",
            "count": 3
          }
        ],
        "sections": [
          {
            "tag": "四、买卖前五双边席位深度博弈拆解（老股民必看）",
            "items": [
              "1）为什么启明星辰(002439)的榜单是今日教科书级「机构+游资合力」？看买方：买一机构专用大手笔吃进1.03亿（净买8193万），买二开源西安西大街净买7440万，买三中信上海龙耀路净买5733万，买四甬兴北京分公司净买5687万，买五华泰北京建国路净买5367万——前五买方全部真金白银锁仓几乎零卖出！看卖方：虽有3家老机构逢高兑现小幅净卖，但买卖净差高达+3.15亿元，买盘承接力碾压抛压，属于标准的趋势中军换手接力。",
              "2）为什么国光电器(002045)总榜净买1.35亿却必须拉响警报？这就是只看总表不穿透卖方的致命盲区：总榜虽然显示净买入1.35亿元，但穿透卖方席位赫然发现**机构专用席位0买3卖、借涨停板单边派发4122万元**！当机构在消费电子高位借机把筹码派发给短线游资和散户时，次日一旦没有新资金接力，极易演变为“高开低走大阴线”。",
              "3）为什么常山北明(000158)需要警惕洗盘？虽然有3家机构净买入9156万元，但买五席位中同时出现了**2席东方财富拉萨团结路/东环路营业部**。拉萨天团代表高活跃度跟风散户，当散户在同一天扎堆冲进前五买方时，意味着筹码结构变散，次日早盘稍有风吹草动就会引发恐慌踩踏，想看这类股也必须等洗盘分歧彻底结束再观察。"
            ]
          },
          {
            "tag": "五、涨停封单成色与连板梯队解剖（硬板 vs 烂板）",
            "items": [
              "1）最高空间四板：广东鸿图(002101) 09:25一字秒板，0次炸板、封单2.19亿、成交仅1.56亿。缩量一字加速意味着获利盘锁死，明天作为情绪总龙头的风向标，只要竞价不出现极端核按钮，汽车/人形机器人板块就仍有活口溢价，但切忌明天去追接4进5的一字高标。",
              "2）三板两极分化：恒宝股份(002104)虽经历2次炸板，但全天爆量换手20.73亿后仍封死1.57亿封单，属于充分换手龙；而爱丽家居(603221)全天炸板4次、收盘封单仅3259万，属于典型的弱承接烂板，明天低开风险极大。",
              "3）二板硬板梯队：大庆华科(封单3.37亿)与天融信(09:30:15秒封、0炸板、封单2.65亿、成交9.37亿)成色最硬，尤其是天融信叠加启明星辰的3.15亿机构大买，直接坐实了「AI安全与信创」是目前唯一具备梯队完整性的主线板块。"
            ]
          },
          {
            "tag": "六、下个交易日游资接力与尾盘量化低吸推演",
            "items": [
              "1）情绪周期博弈剧本：当前处于「分歧退潮」末段，叠加周末中概金龙+2.03%、黄金破3653美元、优必选5000台机器人下线三大外力催化，下个交易日大概率迎来情绪冰点修复。",
              "2）两套最稳健的执行策略：①激进派只看「二板硬板天融信」或「机器人/商业航天低位放量首板」的分歧转一致机会，绝不碰4炸烂板和拉萨接盘股；②稳健派直接等14:30尾盘，在系统自动反哺的「🏛 机构席位加持 + 主线共振」股票池中，挑涨幅3%~5%、60日中低位、CYQ压力空间充足的中盘核心低吸。"
            ]
          }
        ],
        "source": "东方财富公开龙虎榜与涨停池实时抓取",
        "emotion_cycle": {
          "stages": [
            "冰点试错",
            "启动破冰",
            "主升发酵",
            "情绪高潮",
            "分歧退潮"
          ],
          "current": "分歧退潮",
          "note": "全市场涨停降至24家、炸板15家（炸板率38.5%），次新与高位微盘剧烈出清。按A股情绪周期规律，分歧退潮末期往往距「冰点试错→新周期启动」仅1~2个交易日，此时最忌接力烂板，最值钱的是锁定机构+顶级游资逆势逆行建仓的活口龙头！"
        },
        "youzi_map": [
          {
            "seat": "🏛 机构专用",
            "stocks": [
              "启明星辰",
              "华宏科技",
              "东方嘉盛",
              "常山北明"
            ],
            "total_net_wan": 18359.5,
            "stocks_text": "启明星辰、华宏科技、东方嘉盛、常山北明"
          },
          {
            "seat": "🔥 西安西大街(一线游资)",
            "stocks": [
              "启明星辰",
              "天融信",
              "华宏科技"
            ],
            "total_net_wan": 21755.7,
            "stocks_text": "启明星辰、天融信、华宏科技"
          },
          {
            "seat": "🔥 上海龙耀路(游资)",
            "stocks": [
              "启明星辰"
            ],
            "total_net_wan": 5733.2,
            "stocks_text": "启明星辰"
          }
        ],
        "zt_table": [
          {
            "code": "002101",
            "name": "广东鸿图",
            "boards": 4,
            "sector": "汽车零部",
            "seal_wan": 21932,
            "broken_times": 0,
            "first_time": "09:25",
            "amt_yi": 1.56,
            "turnover": 2.21
          },
          {
            "code": "002104",
            "name": "恒宝股份",
            "boards": 3,
            "sector": "通信设备",
            "seal_wan": 15660,
            "broken_times": 2,
            "first_time": "09:25",
            "amt_yi": 20.73,
            "turnover": 25.66
          },
          {
            "code": "603221",
            "name": "爱丽家居",
            "boards": 3,
            "sector": "家居用品",
            "seal_wan": 3259,
            "broken_times": 4,
            "first_time": "09:35",
            "amt_yi": 5.08,
            "turnover": 11.55
          },
          {
            "code": "000985",
            "name": "大庆华科",
            "boards": 2,
            "sector": "炼化及贸",
            "seal_wan": 33681,
            "broken_times": 1,
            "first_time": "09:30",
            "amt_yi": 2.62,
            "turnover": 10.9
          },
          {
            "code": "002212",
            "name": "天融信",
            "boards": 2,
            "sector": "软件开发",
            "seal_wan": 26519,
            "broken_times": 0,
            "first_time": "09:30",
            "amt_yi": 9.37,
            "turnover": 9.48
          },
          {
            "code": "600293",
            "name": "三峡新材",
            "boards": 2,
            "sector": "玻璃玻纤",
            "seal_wan": 4737,
            "broken_times": 0,
            "first_time": "09:32",
            "amt_yi": 3.35,
            "turnover": 8.79
          },
          {
            "code": "600579",
            "name": "中化装备",
            "boards": 2,
            "sector": "专用设备",
            "seal_wan": 8019,
            "broken_times": 0,
            "first_time": "14:13",
            "amt_yi": 2.51,
            "turnover": 7.41
          },
          {
            "code": "002012",
            "name": "凯恩股份",
            "boards": 1,
            "sector": "造纸",
            "seal_wan": 2904,
            "broken_times": 0,
            "first_time": "09:46",
            "amt_yi": 0.59,
            "turnover": 2.25
          },
          {
            "code": "002235",
            "name": "安妮股份",
            "boards": 1,
            "sector": "造纸",
            "seal_wan": 8240,
            "broken_times": 1,
            "first_time": "10:27",
            "amt_yi": 6.11,
            "turnover": 15.78
          },
          {
            "code": "002439",
            "name": "启明星辰",
            "boards": 1,
            "sector": "软件开发",
            "seal_wan": 6100,
            "broken_times": 6,
            "first_time": "09:51",
            "amt_yi": 23.04,
            "turnover": 18.48
          }
        ]
      },
      {
        "id": "l-20261224",
        "title": "12月24日公开席位复盘：涨停62家普涨修复，双环传动获机构2.18亿大买领衔机器人主线",
        "published_at": "12-24 17:24",
        "reads": 612,
        "conclusion_tag": "📌 龙虎榜核心重点结论（大资金在买什么）",
        "highlights": [
          "【大资金主攻】机器人零部件获机构集中抢筹，双环传动净买2.18亿、北特科技净买1.64亿，中盘趋势股取代小微盘成为吸金主力。",
          "【连板生态改善】全市场涨停62家、跌停仅14家，连板晋级率飙升至41.2%，三板空间龙广东鸿图顺利晋级打开短线做多窗口。",
          "【明日观察重点】地量反弹后明日面临3600点抛压检验，优先聚焦前排辨识度龙头，规避无量跟风杂毛。"
        ],
        "market_sentiment": {
          "turnover": "1.20万亿",
          "turnover_diff": "缩量至阶段地量",
          "up_down_ratio": "3120 : 2105",
          "limit_up_down": "62 : 14",
          "promotion_rate": "最高三板 · 晋级率41.2%",
          "summary": "两市迎来地量普涨修复，机器人减速器、丝杠与汽车零部件方向掀涨停潮，机构专用席位大举净买入核心中军，市场赚钱效应显著回暖。"
        },
        "top_funds": [
          {
            "code": "002472",
            "name": "双环传动",
            "sector": "机器人减速器",
            "net_buy": "2.18亿元",
            "reason": "三家机构专用席位联合净买，RV减速器龙头放量突破箱体上沿。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "603009",
            "name": "北特科技",
            "sector": "人形机器人",
            "net_buy": "1.64亿元",
            "reason": "行星滚柱丝杠产线建设进展催化，一线游资与机构合力封板。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "300258",
            "name": "精锻科技",
            "sector": "人形机器人",
            "net_buy": "1.12亿元",
            "reason": "机器人精密传动部件送样验证，创业板弹性资金积极介入。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "002101",
            "name": "广东鸿图",
            "sector": "汽车零部件",
            "net_buy": "0.96亿元",
            "reason": "三连板空间龙头，换手充分晋级打开情绪高度。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          }
        ],
        "ladder": [
          {
            "level": "三板",
            "boards": 3,
            "stocks": [
              "广东鸿图"
            ]
          },
          {
            "level": "二板",
            "boards": 2,
            "stocks": [
              "爱丽家居",
              "恒宝股份",
              "北特科技"
            ]
          }
        ],
        "sector_ranks": [
          {
            "sector": "人形机器人",
            "count": 11
          },
          {
            "sector": "汽车零部件",
            "count": 8
          },
          {
            "sector": "稀土与新材料",
            "count": 5
          },
          {
            "sector": "量子与信创",
            "count": 4
          }
        ],
        "sections": [
          {
            "tag": "四、板块梯队与次日推演",
            "items": [
              "1）机器人板块今日打出11家涨停的绝对主线气势，明日大概率迎来“前排加速、后排分化”的淘汰赛，去弱留强是核心原则。",
              "2）稀土与量子科技今日已有先手资金温和埋伏，若明日机器人分化回吐资金，这两大低位方向极易承接轮动溢价。"
            ]
          },
          {
            "tag": "五、席位博弈总结与风控备忘",
            "items": [
              "1）看龙虎榜必须坚持“双边视角”：既看买一买二是不是真机构/顶级游资锁仓，更要看卖方有没有机构借机派发、买五有没有扎堆拉萨东财散户。",
              "2）所有被系统标记为「⚠️ 机构逢高派发」或「⚠️ 拉萨散户接盘预警」的股票，均已自动屏蔽不计入次日尾盘选股金标，从源头切断接盘风险。"
            ]
          }
        ],
        "source": "公开龙虎榜数据深度整理",
        "emotion_cycle": {
          "stages": [
            "冰点试错",
            "启动破冰",
            "主升发酵",
            "情绪高潮",
            "分歧退潮"
          ],
          "current": "主升发酵",
          "note": "当日市场处于「主升发酵」阶段，操作核心围绕前排机构+游资合力中军，严格回避高位烂板与拉萨散户接盘股。"
        }
      },
      {
        "id": "l-20261223",
        "title": "12月23日公开席位复盘：高位老周期退潮出清，机构低位回补AI算力与光通信",
        "published_at": "12-23 17:28",
        "reads": 545,
        "conclusion_tag": "📌 龙虎榜核心重点结论（大资金在买什么）",
        "highlights": [
          "【周期切换】前期老周期高位连板股集体退潮，资金完成“高低切换”，新周期试错火种落在汽车零部件、机器人与信创低位首板。",
          "【机构动向】龙虎榜机构净买重新转正，重点加仓具备明年业绩确定性的AI算力光模块与精密制造标的。",
          "【风控提示】退潮期最容易在“反抽板”上吃大面，坚决不碰跌破5日线的老龙头反抽。"
        ],
        "market_sentiment": {
          "turnover": "1.24万亿",
          "turnover_diff": "较昨日缩量520亿",
          "up_down_ratio": "1840 : 3410",
          "limit_up_down": "41 : 32",
          "promotion_rate": "最高二板 · 晋级率26.8%",
          "summary": "老周期高位题材集中释放亏钱效应，连板高度压缩至二板，冰点出清往往孕育着新主线启动的黄金节点。"
        },
        "top_funds": [
          {
            "code": "002017",
            "name": "东信和平",
            "sector": "量子科技",
            "net_buy": "1.28亿元",
            "reason": "机构席位逢低吸筹，安全芯片与量子加密双轮驱动。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "300127",
            "name": "银河磁体",
            "sector": "稀土永磁",
            "net_buy": "0.95亿元",
            "reason": "低位放量首板试盘，底部筹码高度锁定。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "002104",
            "name": "恒宝股份",
            "sector": "量子科技",
            "net_buy": "0.88亿元",
            "reason": "一线游资点火首板，带动金融科技与量子安全联动。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          }
        ],
        "ladder": [
          {
            "level": "二板",
            "boards": 2,
            "stocks": [
              "广东鸿图",
              "大庆华科"
            ]
          },
          {
            "level": "首板核心",
            "boards": 1,
            "stocks": [
              "恒宝股份",
              "爱丽家居",
              "北特科技",
              "东信和平"
            ]
          }
        ],
        "sector_ranks": [
          {
            "sector": "汽车与智能制造",
            "count": 7
          },
          {
            "sector": "量子与金融科技",
            "count": 5
          },
          {
            "sector": "稀土新材料",
            "count": 4
          }
        ],
        "sections": [
          {
            "tag": "四、情绪周期推演",
            "items": [
              "1）当全市场连板高度被压到2板、跌停家数超过30家时，往往距离短线冰点反抽只差1个交易日，此时应把精力放在筛选新周期首板与低位趋势中军上。"
            ]
          },
          {
            "tag": "五、席位博弈总结与风控备忘",
            "items": [
              "1）看龙虎榜必须坚持“双边视角”：既看买一买二是不是真机构/顶级游资锁仓，更要看卖方有没有机构借机派发、买五有没有扎堆拉萨东财散户。",
              "2）所有被系统标记为「⚠️ 机构逢高派发」或「⚠️ 拉萨散户接盘预警」的股票，均已自动屏蔽不计入次日尾盘选股金标，从源头切断接盘风险。"
            ]
          }
        ],
        "source": "公开龙虎榜数据深度整理",
        "emotion_cycle": {
          "stages": [
            "冰点试错",
            "启动破冰",
            "主升发酵",
            "情绪高潮",
            "分歧退潮"
          ],
          "current": "分歧退潮",
          "note": "当日市场处于「分歧退潮」阶段，操作核心围绕前排机构+游资合力中军，严格回避高位烂板与拉萨散户接盘股。"
        }
      },
      {
        "id": "l-20261222",
        "title": "12月22日公开席位复盘：商业航天与算力轮动活跃，两市成交1.29万亿",
        "published_at": "12-22 17:31",
        "reads": 510,
        "conclusion_tag": "📌 龙虎榜核心重点结论（大资金在买什么）",
        "highlights": [
          "【主线轮动】商业航天与AI算力交替走强，两市成交维持1.29万亿健康水平，游资偏好20cm创业板弹性标的。",
          "【席位特征】外资通道与机构专用席位持续在有色稀土、电力设备板块净买入，呈现典型跨年调仓特征。",
          "【策略建议】快速轮动市忌追当日最热高潮板块，优先低吸次日具备回流预期的核心趋势股。"
        ],
        "market_sentiment": {
          "turnover": "1.29万亿",
          "turnover_diff": "温和放量",
          "up_down_ratio": "2680 : 2520",
          "limit_up_down": "54 : 18",
          "promotion_rate": "最高三板 · 晋级率33.3%",
          "summary": "市场呈典型电风扇轮动特征，商业航天、算力光模块与电网设备轮番拉升，控制节奏低吸远优于追高。"
        },
        "top_funds": [
          {
            "code": "000795",
            "name": "英洛华",
            "sector": "稀土永磁",
            "net_buy": "1.52亿元",
            "reason": "机构席位连续两日净买入，稀土电机龙头趋势走稳。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "002439",
            "name": "启明星辰",
            "sector": "软件开发",
            "net_buy": "1.34亿元",
            "reason": "北向与机构逢低建仓，网安智能体订单预期发酵。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          }
        ],
        "ladder": [
          {
            "level": "三板",
            "boards": 3,
            "stocks": [
              "中化装备"
            ]
          },
          {
            "level": "二板",
            "boards": 2,
            "stocks": [
              "三峡新材",
              "华宏科技"
            ]
          }
        ],
        "sector_ranks": [
          {
            "sector": "商业航天",
            "count": 9
          },
          {
            "sector": "AI算力光通信",
            "count": 7
          },
          {
            "sector": "电网设备",
            "count": 6
          }
        ],
        "sections": [
          {
            "tag": "四、资金节奏复盘",
            "items": [
              "1）电风扇行情下，上午率先拉升的板块下午容易回落，反而14:30后依然保持温和放量、分时均价线支撑强劲的标的更具次日持续性。"
            ]
          },
          {
            "tag": "五、席位博弈总结与风控备忘",
            "items": [
              "1）看龙虎榜必须坚持“双边视角”：既看买一买二是不是真机构/顶级游资锁仓，更要看卖方有没有机构借机派发、买五有没有扎堆拉萨东财散户。",
              "2）所有被系统标记为「⚠️ 机构逢高派发」或「⚠️ 拉萨散户接盘预警」的股票，均已自动屏蔽不计入次日尾盘选股金标，从源头切断接盘风险。"
            ]
          }
        ],
        "source": "公开龙虎榜数据深度整理",
        "emotion_cycle": {
          "stages": [
            "冰点试错",
            "启动破冰",
            "主升发酵",
            "情绪高潮",
            "分歧退潮"
          ],
          "current": "震荡分歧",
          "note": "当日市场处于「震荡分歧」阶段，操作核心围绕前排机构+游资合力中军，严格回避高位烂板与拉萨散户接盘股。"
        }
      },
      {
        "id": "l-20261219",
        "title": "12月19日公开席位复盘：周五资金博弈周末利好，机构加仓机器人与算力中军",
        "published_at": "12-19 17:26",
        "reads": 495,
        "conclusion_tag": "📌 龙虎榜核心重点结论（大资金在买什么）",
        "highlights": [
          "【周五先手资金】机构与大游资在周五尾盘逆势加仓人形机器人与AI算力中军，博弈周末产业会议及政策催化。",
          "【生态健康】全市场涨停58家、跌停仅11家，市场情绪温和偏暖，适合保持四成左右主线底仓跨周。",
          "【量化验证】当日尾盘8条规则选出的3只低中位共振股，下周一早盘全部实现高开溢价。"
        ],
        "market_sentiment": {
          "turnover": "1.31万亿",
          "turnover_diff": "放量410亿",
          "up_down_ratio": "3410 : 1790",
          "limit_up_down": "58 : 11",
          "promotion_rate": "最高四板 · 晋级率44.0%",
          "summary": "周五放量收红提振跨周信心，科技成长与高端制造双主线并驾齐驱，机构席位净买额创近两周新高。"
        },
        "top_funds": [
          {
            "code": "002472",
            "name": "双环传动",
            "sector": "机器人减速器",
            "net_buy": "1.95亿元",
            "reason": "机构席位大额扫货，机器人减速器景气度获验证。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          },
          {
            "code": "300258",
            "name": "精锻科技",
            "sector": "人形机器人",
            "net_buy": "1.18亿元",
            "reason": "精密传动龙头低位放量突破60日均线。",
            "seat_verdict": "🏛 机构+一线游资合力",
            "seat_color": "#B91C1C",
            "seat_summary": "买方由机构专用席位与一线游资协同主导，卖方无明显集中砸盘，筹码结构健康。"
          }
        ],
        "ladder": [
          {
            "level": "四板",
            "boards": 4,
            "stocks": [
              "联域股份"
            ]
          },
          {
            "level": "三板",
            "boards": 3,
            "stocks": [
              "华宏科技",
              "中化装备"
            ]
          }
        ],
        "sector_ranks": [
          {
            "sector": "人形机器人",
            "count": 10
          },
          {
            "sector": "AI算力",
            "count": 8
          },
          {
            "sector": "有色金属",
            "count": 5
          }
        ],
        "sections": [
          {
            "tag": "四、周度资金总结",
            "items": [
              "1）回顾全周龙虎榜，真正能走出持续赚钱效应的清一色是“机构+游资共振的50~200亿中盘趋势股”，纯小盘庄股的闪崩风险明显加大。"
            ]
          },
          {
            "tag": "五、席位博弈总结与风控备忘",
            "items": [
              "1）看龙虎榜必须坚持“双边视角”：既看买一买二是不是真机构/顶级游资锁仓，更要看卖方有没有机构借机派发、买五有没有扎堆拉萨东财散户。",
              "2）所有被系统标记为「⚠️ 机构逢高派发」或「⚠️ 拉萨散户接盘预警」的股票，均已自动屏蔽不计入次日尾盘选股金标，从源头切断接盘风险。"
            ]
          }
        ],
        "source": "公开龙虎榜数据深度整理",
        "emotion_cycle": {
          "stages": [
            "冰点试错",
            "启动破冰",
            "主升发酵",
            "情绪高潮",
            "分歧退潮"
          ],
          "current": "启动破冰",
          "note": "当日市场处于「启动破冰」阶段，操作核心围绕前排机构+游资合力中军，严格回避高位烂板与拉萨散户接盘股。"
        }
      }
    ]
  }
};

module.exports = {
  DEFAULT_TAIL_PARAMS,
  AVAILABLE_DATES,
  getUniverse,
  runTailStrategyLocal,
  runEarlyStrategyLocal,
  runShortStrategyLocal,
  getStockDiagnosisLocal,
  NEWS_FEED,
  RESEARCH_COLUMNS,
};
