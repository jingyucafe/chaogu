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
  '7x24': [
    { id: 'n1', time: '20:37', date_label: '今天，12月25日，周五', content: '证监会就《加强资信评级机构从事证券评级业务备案管理的规定（征求意见稿）》公开征求意见。', important: true },
    { id: 'n2', time: '19:50', date_label: '今天，12月25日，周五', content: '央行宣布开展2000亿元MLF操作，期限1年，保持年末银行体系流动性合理充裕。', important: true },
    { id: 'n3', time: '19:15', date_label: '今天，12月25日，周五', content: '上交所发布关于进一步优化REITs发行交易机制有关事项的通知，鼓励长期价值投资理念。', important: false },
    { id: 'n4', time: '18:42', date_label: '今天，12月25日，周五', content: '自然资源部集中印发四份矿业权规范性文件，涵盖稀土、锂等19种战略性矿产规划。', important: true },
  ],
  '财经': [
    { id: 'f1', title: '监管层持续优化类平准基金机制，资本市场内在稳定性增强', source: '上海证券报·中国证券网', time: '19:45' },
    { id: 'f2', title: '年末资金面平稳跨年，宽基ETF尾盘再现持续申购放量', source: '证券时报网', time: '18:30' },
    { id: 'f3', title: '消费品以旧换新政策持续发力，全年带动相关销售额超4万亿元', source: '上海证券报·中国证券网', time: '17:26' },
  ],
  '公司': [
    { id: 'c1', title: '启明星辰：智能体安全防护能力获最高等级评估，全年政企订单稳步增长', source: '上海证券报·中国证券网', time: '22:07' },
    { id: 'c2', title: '精锻科技：深化人形机器人核心精密传动部件研发，已向头部客户送样', source: '证券日报', time: '21:15' },
    { id: 'c3', title: '英洛华：钕铁硼永磁材料订单饱满，积极布局新能源与工业电机赛道', source: '上海证券报·中国证券网', time: '20:08' },
  ],
  '基金': [
    { id: 'j1', title: '宽基ETF规模创新高，沪深300与中证A500成为增量资金核心配置方向', source: '上海证券报·中国证券网', time: '21:40' },
    { id: 'j2', title: '科技龙头回暖带动主动权益基金净值修复，机器人与算力主题受关注', source: '证券时报', time: '19:50' },
  ],
};

const RESEARCH_COLUMNS = {
  morning: {
    key: 'morning', title: '财经早读', followers: '86580人关注', badge_color: '#4F46E5',
    intro: '财经早读栏目是根据国内外财经类门户网站相关资讯编辑整理而成，让投资者更快、更清晰了解每日最新财经新闻。',
    articles: [
      {
        id: 'm-20261225', title: '财经早读/2026年12月25日星期五', published_at: '12-25 06:28', reads: 982,
        highlights: ['1、监管层与央行沟通协调，进一步优化资本市场稳定机制', '2、上交所优化REITs发行交易机制，鼓励长期价值投资', '3、央行开展2000亿元MLF操作，呵护年末流动性'],
        sections: [
          { tag: '1.热点聚焦', items: ['REITs发行交易机制优化：引导中长期资金配置与理性询价。', '战略性矿产新规落地：稀土、锂等19种战略矿产规范文件印发。'] },
          { tag: '2.环球市场', items: ['美股三大指数小幅收涨；WTI原油报收每桶80.63美元。'] },
          { tag: '3.产业观察', items: ['人形机器人量产配套提速，减速器与丝杠景气度领先；量子科技与信创受关注。'] },
        ],
        ipo: { new_stocks: '无', new_bonds: '壹连转债', listing_stocks: '羲禾科技', listing_bonds: '无' },
        source: '公开财经资讯整理',
      },
      {
        id: 'm-20261224', title: '财经早读/2026年12月24日星期四', published_at: '12-24 06:30', reads: 1045,
        highlights: ['1、人形机器人产业催化密集，核心零部件关注度升温', '2、年末存量博弈特征明显，紧盯成交量变化'],
        sections: [{ tag: '1.热点聚焦', items: ['智能制造与高端装备国产替代提速，固态电池中试进度加快。'] }],
        ipo: { new_stocks: '无', new_bonds: '无', listing_stocks: '无', listing_bonds: '无' },
        source: '公开财经资讯整理',
      },
    ],
  },
  chief: {
    key: 'chief', title: '首席观点', followers: '87776人关注', badge_color: '#0284C7',
    intro: '首席观点栏目聚焦每日大盘结构、成交量演变与主线板块节奏，结合量化仓位信号提供盘前与盘后策略研判。',
    articles: [
      {
        id: 'c-20261225', title: '冲关3600未果，题材分化加剧，紧盯量能与板块共振', published_at: '12-25 16:27', reads: 521,
        sections: [
          { tag: '市场判断', items: ['沪指冲高回落，两市成交额1.23万亿元；稀土永磁、量子科技与网络安全逆势活跃，前期高位题材兑现。'] },
          { tag: '投研结论', items: ['年末存量博弈阶段，坚持「低位企稳 + 板块共振 + 温和放量」，严格回避高位滞涨与尾盘偷袭拉升。'] },
        ],
        source: '鲸鱼智投投研团队',
      },
      {
        id: 'c-20261224', title: '重结构轻指数，注意机器人板块分化，去弱留强', published_at: '12-24 09:30', reads: 440,
        sections: [
          { tag: '市场判断', items: ['资金高度聚焦于具备产业落地预期的核心赛道，减速器与精密传动领涨。'] },
          { tag: '投研结论', items: ['依托十全十美红色关注区与筹码支撑位做好止损风控。'] },
        ],
        source: '鲸鱼智投投研团队',
      },
    ],
  },
  lhb: {
    key: 'lhb', title: '龙虎榜复盘', followers: '83792人关注', badge_color: '#DC2626',
    intro: '龙虎榜复盘聚焦大资金与机构席位动向、连板高度与市场情绪周期，助力盘后高效复盘。',
    articles: [
      {
        id: 'l-20261225', title: '12月25日龙虎榜复盘：两市成交1.23万亿，稀土与信创获资金逆势抢筹', published_at: '12-25 17:25', reads: 398,
        market_sentiment: {
          turnover: '1.23万亿', turnover_diff: '较昨日放量282亿', up_down_ratio: '735 : 4788', limit_up_down: '29 : 90', promotion_rate: '37.5%',
          summary: '大盘震荡分化，高位题材退潮，稀土永磁、软件开发与量子科技成为活跃资金避风港，短线风险释放后静待修复。',
        },
        top_funds: [
          { code: '002439', name: '启明星辰', sector: '软件开发', net_buy: '3.15亿元', reason: '日涨幅偏离值达7%，机构大额净买入，AI安全智能体落地催化。' },
          { code: '002212', name: '天融信', sector: '软件开发', net_buy: '2.52亿元', reason: '连续三日涨幅偏离值20%，后量子密码迁移与智算云共振。' },
          { code: '002645', name: '华宏科技', sector: '稀土永磁', net_buy: '1.37亿元', reason: '矿业权规范文件落地叠加稀土回收景气回升。' },
        ],
        ladder: [
          { level: '四板', stocks: ['广东鸿图'] },
          { level: '三板', stocks: ['爱丽家居', '恒宝股份'] },
          { level: '二板', stocks: ['天融信', '大庆华科', '三峡新材', '中化装备'] },
        ],
        source: '公开龙虎榜数据整理',
      },
    ],
  },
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
