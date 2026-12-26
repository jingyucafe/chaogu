// 鲸鱼智投 - 内置离线完整引擎（当未启动 Python 后端时无缝提供真实算法计算与全套展示数据）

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
      stage = 'main_wave'; label = '主升擒龙'; color = '#E83838'; score = Math.min(98, Math.round(72 + slope * 4 + spread * 3));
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
    title: '尾盘量化选股',
    subtitle: '尾盘进，早盘出',
    tags: ['尾盘进，早盘出', '海选4条+复选4条'],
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
    title: '早盘量化选股',
    subtitle: '盘前选股，快人一步',
    tags: ['盘前选股，快人一步', '09:25集合竞价'],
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
        { color: '#E83838', title: '红色关注区', desc: '均线转强多头、量能温和放大且位置安全，具备短线关注条件。' },
        { color: '#8B5CF6', title: '紫色减仓区', desc: '短线乖离偏大或高位滞涨上影，提示逢高分批止盈减仓。' },
        { color: '#F59E0B', title: '黄色离场区', desc: '跌破10日生命线且趋势转弱，提示果断止损控制回撤。' },
      ],
    },
    qushiwang: {
      current: qswSeries[qswSeries.length - 1],
      series: qswSeries.slice(-35),
      guide: [
        { color: '#E83838', title: '主升擒龙', desc: '快线强势上穿慢线，股价沿通道上轨推进，顺势跟踪。' },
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
    "title": "财经早读",
    "followers": "86580人关注",
    "intro": "每日 08:00 自动汇总国内外重磅快讯、隔夜美股港股真实点位、宏观政策、产业主线与新股申购日历。统一采用「先30秒核心结论 → 再深度全文」金字塔阅读结构。",
    "badge_color": "#4F46E5",
    "articles": [
      {
        "id": "m-20261226",
        "title": "财经早读 / 2026年12月26日 星期六（实盘实时汇总）",
        "published_at": "12-26 08:00",
        "reads": 1486,
        "conclusion_tag": "📌 30秒核心重点结论（先看重点）",
        "highlights": [
          "【外盘与开盘风向】隔夜美股全线收涨（道指+0.86%、标普+0.71%、纳指+0.63%），恒生指数涨0.46%，下个交易日外围情绪偏暖，重点观察早盘前30分钟成交额能否放量承接。",
          "【新闻→板块与高低位映射】今日五大催化中，「商业航天、高压超充」属🔥低位刚发酵（赔率占优），「人形机器人、稀土黄金」属🟢主升共振（适合回踩低吸），「软件AI安全」昨日大涨后属🟡中高位加速（切忌竞价追高）。",
          "【宏观与中长线定调】屠光绍强调居民财富长期向金融市场迁移，北京“十五五”金融规划推进北交所/新三板一体化改革，流动性与制度红利共同托底跨年结构性行情。",
          "【打新与操作纪律】今日无新股/转债申购（下周预告：金海转债12-28、九目化学12-29、保伦股份12-30）；策略上切忌无量高开追涨，紧盯主线低中位放量共振标的。"
        ],
        "sections": [
          {
            "tag": "1.热点聚焦（早间重磅电报）",
            "items": [
              "1）【我国成功发射遥感五十六号04-09星】12月26日19时40分，我国在酒泉卫星发射中心使用长征四号乙运载火箭，成功将遥感五十六号04-09星发射升空，卫星顺利进入预定轨道，发射任务取得圆满成功。",
              "2）【优必选工业人形机器人累计下线突破5000台】12月26日，优必选工业人形机器人累计下线突破5000台。仪式现场，数十台Walker S3同时自主出箱，第5000台工业人形机器人Walker S3跑步登场。优必选累计量产的5000台工业人形机器人，覆盖Walker S系列、Cruzr S2、Cruzr Y1等多款产品，面向不同工业任务形成丰富产品矩阵，为行业提供多场景落地实践样本。",
              "3）据报道，伊拉克内政部长下令在巴格达各地部署安全部队，并加强各项安保措施。",
              "4）【长虹美菱绵阳洗衣机生产基地投产 规划年产能200万台】12月26日，长虹美菱(000521)旗下绵阳洗衣机生产基地正式投产，首台滚筒洗衣机顺利下线。据悉，绵阳基地总投资超5亿元，规划年产能达200万台，自动化率达到75%，定位高附加值智能制造基地。",
              "5）【全国大众冰雪季主会场首次设在广东】以“冰雪耀湾区一起向未来”为主题的第十三届全国大众冰雪季26日在广东深圳启动。这也是该活动主会场首次设在华南地区。据介绍，作为主会场城市，深圳全市10个区将推出五大类22项冰雪主题活动。广州、珠海、汕头等省内城市同步推出特色配套活动。全国各地分会场也将因地制宜开展群众性冰雪赛事活动，邀广大群众共享冰雪运动之乐。"
            ]
          },
          {
            "tag": "2.环球市场（隔夜真实点位与映射）",
            "items": [
              "1）美股主要指数：道琼斯报收 50539.15 点（+0.86%）；标普500报收 7430.93 点（+0.71%）；纳斯达克报收 25187.15 点（+0.63%）。科技成长与工业制造板块领涨，风险偏好明显回升。",
              "2）港股市场：恒生指数报收 22697.41 点（+0.46%），科技互联网与高股息红利双线企稳。",
              "3）大宗与外盘映射研判：国际原油与贵金属维持高位震荡，美股科技回暖叠加工业机器人量产新闻，预计对A股机器人、算力光通信与黄金资源方向形成直接正向映射；但需注意若集合竞价高开幅度超过3%，切勿盲目竞价抢筹，等待分时回踩均价线确认承接更安全。"
            ]
          },
          {
            "tag": "3.宏观经济与金融政策",
            "items": [
              "1）居民财富配置趋势深化：上海新金融研究院理事长屠光绍表示，当前居民财富结构呈现由不动产向金融市场转移的长期趋势，中长期权益资产配置需求正在系统性抬升。",
              "2）北京印发“十五五”金融业发展规划：明确提出推动北交所、新三板一体化改革发展，系统推进金融机构数智化转型，支持稳妥安全应用人工智能、区块链等前沿数字技术。",
              "3）年末流动性平稳呵护：央行前期开展2000亿元MLF操作，有效平抑跨年资金面季节性波动，同时央行与证监会深化沟通协调，持续优化支持资本市场稳定机制。",
              "4）REITs与长钱入市提速：上交所进一步优化REITs发行交易机制，强化差异化锁定期安排，引导险资与社保等中长期耐心资本理性询价与配置。",
              "5）区域消费与内需政策协同：第十三届全国大众冰雪季主会场首次设在广东深圳，文旅体商融合消费持续扩容，各地新年促消费与设备更新接续政策进入密集发布窗。"
            ]
          },
          {
            "tag": "4.产业观察与A股核心映射",
            "items": [
              "1）人形机器人量产加速：12月26日优必选工业人形机器人累计下线突破5000台，数十台Walker S3现场同时自主出箱，标志着具身智能正由样机验证全面迈向工业规模化交付阶段，重点映射精密减速器、行星滚柱丝杠、灵巧手与传感器供应链。",
              "2）商业航天密集发射：12月26日19时40分，我国在酒泉卫星发射中心使用长征四号乙运载火箭成功发射遥感五十六号04-09星，高频次一箭多星发射进一步夯实卫星制造、星间激光通信与航天测控板块订单能见度。",
              "3）新能源超充与绿色燃料落地：比亚迪第3000座闪充高速站正式落成，中国天楹首批电制甲醇发车，高压快充桩、液冷超充模块及绿氢/绿醇产业链景气度持续验证。",
              "4）黄金与战略性矿产：新疆腾龙岭矿区新探明27.4吨大型金矿资源，叠加自然资源部印发19种战略性矿产（含稀土、锂、高纯石英矿）规范文件，有色资源重估逻辑持续强化。",
              "5）光通信新材料与消费渠道变革：出光兴产计划推进光通信组件新材料“EO聚合物”商业化；茅台来年加码代售制并采取渠道赛马机制，消费龙头渠道改革与算力光互联升级同步受到机构跟踪。"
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
        ]
      },
      {
        "id": "m-20261225",
        "title": "财经早读 / 2026年12月25日 星期五",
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
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "壹连转债",
          "listing_stocks": "羲禾科技",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理"
      },
      {
        "id": "m-20261224",
        "title": "财经早读 / 2026年12月24日 星期四",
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
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "无",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理"
      },
      {
        "id": "m-20261223",
        "title": "财经早读 / 2026年12月23日 星期三",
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
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "无",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理"
      },
      {
        "id": "m-20261222",
        "title": "财经早读 / 2026年12月22日 星期二",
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
          }
        ],
        "ipo": {
          "new_stocks": "无",
          "new_bonds": "无",
          "listing_stocks": "无",
          "listing_bonds": "无"
        },
        "source": "公开财经资讯深度整理"
      }
    ]
  },
  "chief": {
    "key": "chief",
    "title": "首席观点",
    "followers": "87776人关注",
    "intro": "每日 16:00 结合全市场量能广度、板块轮动、龙虎榜大资金动向与尾盘量化8条规则复盘输出深度策略报告。统一「先重点结论 → 再详细拆解」。",
    "badge_color": "#0284C7",
    "articles": [
      {
        "id": "c-20261225",
        "title": "12月25日首席观点：大小盘剪刀差+1.98%、炸板率38.5%，弃微盘抱团中盘真主线",
        "published_at": "12-25 16:27",
        "reads": 892,
        "conclusion_tag": "📌 首席核心重点结论（用真数据说话，先看判断）",
        "highlights": [
          "【风格撕裂铁证 · 控仓去弱】沪深300（-0.68%）跑赢国证2000小微盘（-2.66%）高达 +1.98%！数据直接证明主力正在暴力撤离30亿以下微盘题材，向50~200亿中盘核心集中。",
          "【打板生态预警】全市场真实涨停 24 家、炸板 15 家，封板率仅 61.5%（炸板率高达 38.5%）——盘中追打后排跟风股极易炸板吃大面，坚决放弃盲目追板！",
          "【机构真实去向】穿透龙虎榜营业部可见：机构+一线游资真金白银合力抢筹启明星辰（机构净买7266万）、华宏科技（机构净买3269万）；但同时机构在国光电器借机砸盘4122万，常山北明买五惊现2席拉萨散户！",
          "【仓位与执行铁律】总仓位压在 20%~30%（弱市防守/轻仓精选）。只看「50~200亿中盘 + 60日中低位 + CYQ筹码锁仓」，跌破止损价机械离场绝不补仓。"
        ],
        "sections": [
          {
            "tag": "1.大小盘风格剪刀差与炸板率硬拆解",
            "items": [
              "1）指数风格剪刀差：上证指数收报 3557.74 点（-0.72%），沪深300 仅跌 -0.68%，创业板指跌 -2.18%，而代表小微盘的国证2000重挫 -2.66%（大小盘剪刀差达 +1.98%）。这种极端剪刀差意味着：拿微盘题材的账户今天普遍回撤 3%~6%，而死守大中盘核心的账户几乎全身而退。",
              "2）真实炸板率敲响警钟：全天共有 39 只股票触及涨停，最终只有 24 只封住、15 只炸板，炸板率高达 38.5%！历史上炸板率超 35% 的交易日，盘中追高打后排次日亏损概率超过 70%，管住手不追高就是赚钱。"
            ]
          },
          {
            "tag": "2.领涨主线TOP5与承压方向",
            "items": [
              "1）领涨主线 TOP5：软件开发/AI安全(+3.45%)、机械行业·机器人减速器(+3.18%)、人形机器人(+2.95%)、有色金属·稀土永磁(+2.85%)、量子科技(+2.41%)。共同特点是有真实产业新闻或部委文件催化，且机构与活跃游资形成合力。",
              "2）弱势承压方向：纺织服饰(-0.62%)、传统地产链及前期无基本面支撑的高位连板微盘股。高位跌停家数明显增多，表明短线投机资金正在强制出清后排跟风票。"
            ]
          },
          {
            "tag": "3.量化8条规则当日精选与避坑复盘",
            "items": [
              "1）今日精选特征：通过「14:30海选4条 + 复选5维体检」脱颖而出的英洛华、银河磁体、双环传动、精锻科技、北特科技等标的，全部满足流通市值50~200亿、涨幅温和在3.4%~4.6%、换手5.6%~8.1%且均线刚形成多头初发散，同时叠加了龙虎榜机构净买或3~4板主线板块共振加分。",
              "2）风控拦截复盘：引擎自动剔除了广东鸿图（已处于60日90%+高位，存在均线诱多派发风险）、爱丽家居（全天横盘仅在14:15后突发偷袭拉升，次日极易低开闷杀）、扬州金泉（所属纺织板块翻绿无共振，一日游风险高）以及命中30日立案/预亏公告雷的标的。"
            ]
          },
          {
            "tag": "4.下个交易日双情景预案与风控纪律",
            "items": [
              "1）情景一（早盘放量修复）：若下个交易日开盘前30分钟两市成交同比放大15%以上，且周末催化的人形机器人（优必选5000台下线）、商业航天（遥感五十六号发射）带动科技成长高开走强，持仓标的沿分时均价线持有，冲高接近个股CYQ压力峰时分批落袋。",
              "2）情景二（缩量冲高回落或惯性下探）：切忌在分歧初期急于抄底补仓！若标的跌破诊断页标注的「建议止损价」或有效击穿10日生命线，必须机械止损离场，保护本金等待情绪温度重新站上65分再加仓。"
            ]
          }
        ],
        "source": "鲸鱼智投首席策略量化团队",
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
          "【仓位建议】总仓位可温和提升至 40%~50%，优先沿着「十全十美红色关注区 + 趋势王多头蓄势」布局回踩5日线低吸机会。",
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
          }
        ],
        "source": "鲸鱼智投首席策略量化团队"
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
          }
        ],
        "source": "鲸鱼智投首席策略量化团队"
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
          }
        ],
        "source": "鲸鱼智投首席策略量化团队"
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
          "【实战心法】用「模拟持仓账本」严格记录每一笔止损与CYQ止盈执行率，把交易从凭感觉升级为可复盘、可迭代的概率系统。"
        ],
        "sections": [
          {
            "tag": "1.60日无未来函数回测的三大启示",
            "items": [
              "1）不要迷信“次日最高涨幅”：很多策略只敢晒次日最高点，但普通人很难卖在最高价。真正能落地的是盯紧「T+1开盘胜率」和「T+1收盘均益」，同时提前挂好CYQ压力位分批止盈单。",
              "2）牛/震/熊必须切换参数档位：在放量牛市中可以把涨幅上限放宽至6.5%、换手放宽至14%；但在弱市缩量阶段必须切回「弱市防守档」，把60日分位压到60%以下、盈亏比提到2.0以上。"
            ]
          },
          {
            "tag": "2.下周执行清单",
            "items": [
              "1）每天08:00看财经早读30秒结论，圈定当日主线板块；",
              "2）每天14:30运行尾盘8条筛选，重点挑带「🏛 机构席位加持 / 🔥 主线连板共振」金标的标的；",
              "3）买入后第一时间在系统记入止损价与CYQ止盈价，触线坚决执行不幻想。"
            ]
          }
        ],
        "source": "鲸鱼智投首席策略量化团队"
      }
    ]
  },
  "lhb": {
    "key": "lhb",
    "title": "龙虎榜复盘",
    "followers": "83792人关注",
    "intro": "每日 17:30 自动抓取真实龙虎榜净买入前列（Top 8）、机构与游资席位动向、涨停连板天梯与主线板块涨停梯队，并自动反哺量化选股金标。",
    "badge_color": "#DC2626",
    "articles": [
      {
        "id": "l-20261225",
        "title": "12月25日龙虎榜席位穿透：封板率61.5%，揭秘机构7266万抢筹与拉萨接盘陷阱",
        "published_at": "12-25 17:30",
        "reads": 768,
        "conclusion_tag": "📌 龙虎榜席位穿透核心结论（先看真主力与避坑）",
        "highlights": [
          "【真机构+游资合力】穿透买卖前五营业部，启明星辰（机构净买7,266万 + 西安西大街/上海龙耀路/北京建国路三路游资共振）、华宏科技（机构净买3,269万 + 西安西大街）是今日含金量最高的两大真合力标的。",
          "【避坑警报① · 机构暗中砸盘】国光电器表面总榜净买1.35亿元，但穿透席位发现机构专用席位「0买3卖」合计净卖出 4,122 万元！属于典型游资拉高、机构借势派发，切忌只看总表无脑追高！",
          "【避坑警报② · 拉萨散户接盘】常山北明虽然有机构净买9,156万，但买五中惊现 2 席「东方财富拉萨散户大本营」，散户接盘意愿过热，次日早盘需防剧烈分歧洗盘。",
          "【封板生态与选股反哺】真实封板率仅 61.5%（涨停24家 : 炸板15家），系统已自动屏蔽国光电器、常山北明，仅把真机构合力主线反哺到尾盘选股金标。"
        ],
        "market_sentiment": {
          "turnover": "1.23万亿",
          "turnover_diff": "封板率 61.5%",
          "up_down_ratio": "735 : 4788",
          "limit_up_down": "24涨 : 15炸",
          "seal_rate": "61.5%",
          "broken_rate": "38.5%",
          "promotion_rate": "最高四板",
          "summary": "今日全市场真实涨停 24 家、炸板 15 家（封板率 61.5% / 炸板率 38.5%），沪深300跑赢国证2000达 +1.98%。下面已将龙虎榜净买前8大标的的真实买卖前五营业部全部穿透，一眼分清真机构抢筹与散户接盘陷阱。"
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
            "tag": "四、席位深度博弈：机构真买 vs 机构砸盘 vs 拉萨散户接盘",
            "items": [
              "1）真机构+一线游资合力阵营：启明星辰（机构净买7,266万 + 开源西安西大街净买7,440万 + 中信上海龙耀路净买5,733万）、华宏科技（3家机构净买3,269万 + 开源西安西大街），两只标的均属于中盘流动性充裕的真主线龙头，机构与顶级游资达成共振。",
              "2）表面净买、实则机构砸盘警报：国光电器总表看似净买入1.35亿元，但穿透明细显示3家机构专用席位趁拉升净卖出4,122万元，买方全靠游资与普通营业部承接——这种票次日一旦失去承接极易低开回吐。",
              "3）拉萨东财散户扎堆警示：常山北明买五同时出现2席东方财富拉萨营业部，说明散户情绪过度一致，老手遇此席位结构宁可等次日分歧换手充分后再观察，绝不早盘无脑追高。"
            ]
          },
          {
            "tag": "五、下个交易日短线接力与低吸推演",
            "items": [
              "1）高标承接观察：重点盯紧四板龙广东鸿图及三板恒宝股份的早盘竞价量能。若空间龙能保持良性换手不核按钮，主线低位首板与1进2接力仍具溢价。",
              "2）机构趋势股低吸打法：像启明星辰、英洛华、双环传动这类流通市值超百亿的机构净买标的，切忌追高打板，最舒服的买点是次日早盘分歧回踩5日均线或尾盘14:30确认承接后低吸。"
            ]
          }
        ],
        "source": "东方财富公开龙虎榜与涨停池实时抓取"
      },
      {
        "id": "l-20261224",
        "title": "12月24日龙虎榜复盘：涨停62家普涨修复，双环传动获机构2.18亿大买领衔机器人主线",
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
            "reason": "三家机构专用席位联合净买，RV减速器龙头放量突破箱体上沿。"
          },
          {
            "code": "603009",
            "name": "北特科技",
            "sector": "人形机器人",
            "net_buy": "1.64亿元",
            "reason": "行星滚柱丝杠产线建设进展催化，一线游资与机构合力封板。"
          },
          {
            "code": "300258",
            "name": "精锻科技",
            "sector": "人形机器人",
            "net_buy": "1.12亿元",
            "reason": "机器人精密传动部件送样验证，创业板弹性资金积极介入。"
          },
          {
            "code": "002101",
            "name": "广东鸿图",
            "sector": "汽车零部件",
            "net_buy": "0.96亿元",
            "reason": "三连板空间龙头，换手充分晋级打开情绪高度。"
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
          }
        ],
        "source": "公开龙虎榜数据深度整理"
      },
      {
        "id": "l-20261223",
        "title": "12月23日龙虎榜复盘：高位老周期退潮出清，机构低位回补AI算力与光通信",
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
            "reason": "机构席位逢低吸筹，安全芯片与量子加密双轮驱动。"
          },
          {
            "code": "300127",
            "name": "银河磁体",
            "sector": "稀土永磁",
            "net_buy": "0.95亿元",
            "reason": "低位放量首板试盘，底部筹码高度锁定。"
          },
          {
            "code": "002104",
            "name": "恒宝股份",
            "sector": "量子科技",
            "net_buy": "0.88亿元",
            "reason": "一线游资点火首板，带动金融科技与量子安全联动。"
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
          }
        ],
        "source": "公开龙虎榜数据深度整理"
      },
      {
        "id": "l-20261222",
        "title": "12月22日龙虎榜复盘：商业航天与算力轮动活跃，两市成交1.29万亿",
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
            "reason": "机构席位连续两日净买入，稀土电机龙头趋势走稳。"
          },
          {
            "code": "002439",
            "name": "启明星辰",
            "sector": "软件开发",
            "net_buy": "1.34亿元",
            "reason": "北向与机构逢低建仓，网安智能体订单预期发酵。"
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
          }
        ],
        "source": "公开龙虎榜数据深度整理"
      },
      {
        "id": "l-20261219",
        "title": "12月19日龙虎榜复盘：周五资金博弈周末利好，机构加仓机器人与算力中军",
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
            "reason": "机构席位大额扫货，机器人减速器景气度获验证。"
          },
          {
            "code": "300258",
            "name": "精锻科技",
            "sector": "人形机器人",
            "net_buy": "1.18亿元",
            "reason": "精密传动龙头低位放量突破60日均线。"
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
          }
        ],
        "source": "公开龙虎榜数据深度整理"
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
