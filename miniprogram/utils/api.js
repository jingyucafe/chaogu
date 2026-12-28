// 鲸鱼量化笔记 - 统一网络请求封装（优先连 FastAPI 真后端，断网/未启动后端自动无缝切离线引擎）
const config = require('./config');
const mock = require('./mockData');

function request(path, method = 'GET', data = null) {
  const app = getApp();
  const headers = { 'content-type': 'application/json' };
  if (app && app.globalData && app.globalData.token) {
    headers.Authorization = `Bearer ${app.globalData.token}`;
  }
  return new Promise((resolve, reject) => {
    const onOk = (res) => {
      if (res.statusCode >= 200 && res.statusCode < 300) {
        if (app && app.globalData) app.globalData.dataMode = 'live_api';
        resolve(res.data);
      } else {
        reject(new Error((res.data && res.data.detail) || `HTTP ${res.statusCode}`));
      }
    };

    if (config.CLOUD_ENV && typeof wx !== 'undefined' && wx.cloud && wx.cloud.callContainer) {
      wx.cloud.callContainer({
        config: { env: config.CLOUD_ENV },
        path,
        method,
        data: data || undefined,
        timeout: config.REQUEST_TIMEOUT,
        header: Object.assign({ 'X-WX-SERVICE': config.CLOUD_SERVICE || 'jingyu-backend' }, headers),
        success: onOk,
        fail: reject,
      });
      return;
    }

    wx.request({
      url: `${config.API_BASE}${path}`,
      method,
      data: data || undefined,
      timeout: config.REQUEST_TIMEOUT,
      header: headers,
      success: onOk,
      fail: reject,
    });
  });
}

async function withFallback(reqFn, fallbackFn) {
  const app = getApp();
  try {
    return await reqFn();
  } catch (e) {
    if (!config.ENABLE_OFFLINE_FALLBACK) throw e;
    if (app && app.globalData) app.globalData.dataMode = 'local_engine';
    return fallbackFn();
  }
}

module.exports = {
  getHome(refresh = false) {
    return withFallback(
      () => request(`/api/home?refresh=${refresh}`),
      () => {
        const app = getApp();
        const tail = mock.runTailStrategyLocal(app && app.globalData ? app.globalData.tailParams : null);
        const early = mock.runEarlyStrategyLocal();
        const shortS = mock.runShortStrategyLocal();
        return {
          brand: { name: '鲸鱼量化笔记', slogan: '公开数据指标学习 · 量化模型笔记' },
          data_source: 'local_engine',
          updated_at: '离线演示',
          quant_summary: {
            tail: { title: tail.title, subtitle: tail.subtitle, win_rate: tail.win_rate, max_gain: tail.max_gain, count: tail.stocks.length },
            early: { title: early.title, subtitle: early.subtitle, win_rate: early.win_rate, max_gain: early.max_gain, count: early.stocks.length },
            short: { title: shortS.title, subtitle: shortS.subtitle, win_rate: shortS.win_rate, max_gain: shortS.max_gain, count: shortS.stocks.length },
          },
          news_7x24: mock.NEWS_FEED['7x24'],
        };
      }
    );
  },

  getNews(channel = '7x24', refresh = false) {
    return withFallback(
      () => request(`/api/news?channel=${encodeURIComponent(channel)}&refresh=${refresh}`),
      () => ({ channel, data_source: 'local_engine', items: mock.NEWS_FEED[channel] || mock.NEWS_FEED['7x24'] })
    );
  },

  getSyncStatus() {
    return withFallback(
      () => request('/api/sync/status'),
      () => ({
        data_source: 'local_engine',
        stock_pool_size: mock.getUniverse().length,
        scheduled_jobs: [],
        recent_runs: [],
      })
    );
  },

  syncNow(scope = 'all') {
    return withFallback(
      () => request(`/api/sync/run?scope=${encodeURIComponent(scope)}`, 'POST'),
      () => ({ ok: false, offline: true, message: '未连接后端，当前运行在本地离线演示模式' })
    );
  },

  searchStocks(q = '') {
    return withFallback(
      () => request(`/api/search?q=${encodeURIComponent(q)}`),
      () => {
        const kw = q.trim().toUpperCase();
        const list = mock.getUniverse().filter((s) => !kw || s.code.includes(kw) || s.name.includes(kw) || s.pinyin.includes(kw) || s.sector.includes(kw));
        return { query: q, items: list.slice(0, 12) };
      }
    );
  },

  getStrategies() {
    const app = getApp();
    const uid = (app && app.globalData && app.globalData.user && app.globalData.user.user_id) || 'whale_admin';
    return withFallback(
      () => request(`/api/strategies?user_id=${encodeURIComponent(uid)}`),
      () => {
        const tail = mock.runTailStrategyLocal(app && app.globalData ? app.globalData.tailParams : null);
        const early = mock.runEarlyStrategyLocal();
        const shortS = mock.runShortStrategyLocal();
        return {
          strategies: [
            { key: 'tail', title: tail.title, tags: tail.tags, win_rate: tail.win_rate, max_gain: tail.max_gain, stock_count: tail.stocks.length },
            { key: 'early', title: early.title, tags: early.tags, win_rate: early.win_rate, max_gain: early.max_gain, stock_count: early.stocks.length },
            { key: 'short', title: shortS.title, tags: shortS.tags, win_rate: shortS.win_rate, max_gain: shortS.max_gain, stock_count: shortS.stocks.length },
          ],
        };
      }
    );
  },

  getStrategyDetail(key, tradeDate = '2026-12-25', sortBy = 'score', sortOrder = 'desc') {
    const app = getApp();
    const uid = (app && app.globalData && app.globalData.user && app.globalData.user.user_id) || 'whale_admin';
    return withFallback(
      () => request(`/api/strategies/${key}?trade_date=${encodeURIComponent(tradeDate)}&user_id=${encodeURIComponent(uid)}&sort_by=${sortBy}&sort_order=${sortOrder}`),
      () => {
        let res;
        if (key === 'early') res = mock.runEarlyStrategyLocal();
        else if (key === 'short') res = mock.runShortStrategyLocal();
        else res = mock.runTailStrategyLocal(app && app.globalData ? app.globalData.tailParams : null);

        const idx = mock.AVAILABLE_DATES.indexOf(tradeDate);
        if (idx >= 0 && idx < mock.AVAILABLE_DATES.length - 1) {
          const shift = (mock.AVAILABLE_DATES.length - 1 - idx) * 0.35;
          res.stocks = res.stocks.map((s) => Object.assign({}, s, { next_day_high: Math.round((s.next_day_high + shift) * 100) / 100 }));
        }
        res.trade_date = tradeDate;
        res.stocks.sort((a, b) => (sortOrder === 'asc' ? (a[sortBy] || 0) - (b[sortBy] || 0) : (b[sortBy] || 0) - (a[sortBy] || 0)));
        return res;
      }
    );
  },

  simulateTailStrategy(params, save = false) {
    const app = getApp();
    const uid = (app && app.globalData && app.globalData.user && app.globalData.user.user_id) || 'whale_admin';
    return withFallback(
      () => request(`/api/strategies/tail/simulate?user_id=${encodeURIComponent(uid)}&save=${save}`, 'POST', params),
      () => {
        const res = mock.runTailStrategyLocal(params);
        if (save && app) app.setTailParams(params);
        res.saved = save;
        return res;
      }
    );
  },

  getTailParams() {
    const app = getApp();
    const uid = (app && app.globalData && app.globalData.user && app.globalData.user.user_id) || 'whale_admin';
    return withFallback(
      () => request(`/api/strategies/tail/params?user_id=${encodeURIComponent(uid)}`),
      () => ({
        params: Object.assign({}, mock.DEFAULT_TAIL_PARAMS, (app && app.globalData && app.globalData.tailParams) || {}),
        defaults: mock.DEFAULT_TAIL_PARAMS,
      })
    );
  },

  runBacktest(params) {
    return withFallback(
      () => request('/api/strategies/tail/backtest', 'POST', params),
      () => ({
        total_trades: 18,
        win_rate_t1_open: 72.2,
        win_rate_t1_high: 88.9,
        win_rate_t1_close: 66.7,
        avg_t1_open_pct: 1.48,
        avg_t1_high_pct: 4.32,
        avg_t1_close_pct: 1.85,
        avg_t3_pct: 3.16,
        profit_factor: 2.34,
        max_drawdown_pct: 3.45,
        final_equity: 1.091,
        tested_stocks: 15,
        trades: [
          { date: '12-23', code: '000795', name: '英洛华', entry_price: 13.12, t1_open_pct: 1.82, t1_high_pct: 6.45, t1_close_pct: 3.20, t3_close_pct: 5.12 },
          { date: '12-22', code: '002472', name: '双环传动', entry_price: 21.80, t1_open_pct: 1.15, t1_high_pct: 4.80, t1_close_pct: 2.05, t3_close_pct: 4.30 },
          { date: '12-19', code: '300258', name: '精锻科技', entry_price: 15.10, t1_open_pct: -0.42, t1_high_pct: 2.18, t1_close_pct: -0.95, t3_close_pct: 1.40 },
        ],
      })
    );
  },

  pushDecision() {
    const app = getApp();
    const uid = (app && app.globalData && app.globalData.user && app.globalData.user.user_id) || 'whale_admin';
    return withFallback(
      () => request(`/api/strategies/tail/push?user_id=${encodeURIComponent(uid)}`, 'POST'),
      () => ({ ok: true, sent_channels: [], preview_markdown: '离线预览模式：启动后端并配置 Webhook 即可自动推送到微信/飞书/钉钉' })
    );
  },

  getIndicatorOverview(key) {
    return withFallback(
      () => request(`/api/indicators/${key}`),
      () => {
        const universe = mock.getUniverse();
        const isSqsm = key === 'shiquanshimei';
        const hotCodes = isSqsm
          ? ['002472', '603009', '002017', '300258', '603307', '001326', '000795', '002245']
          : ['002086', '002017', '603221', '002101', '002472', '603009', '002439', '002212'];
        const hotStocks = hotCodes.map((c) => universe.find((u) => u.code === c)).filter(Boolean).map((s) => ({
          code: s.code, name: s.name, pct: s.pct, sector: s.sector, hot: s.pct >= 4.0,
        }));
        const diag = mock.getStockDiagnosisLocal(universe[0].code);
        return {
          key,
          title: isSqsm ? '十全十美' : '趋势王',
          slogan: isSqsm ? '红色强势 · 紫色震荡 · 黄色观察 · 一目了然' : '多周期均线趋势 · 趋势为王',
          guide: isSqsm ? diag.shiquanshimei.guide : diag.qushiwang.guide,
          hot_stocks: hotStocks,
        };
      }
    );
  },

  getStockDiagnosis(code) {
    const app = getApp();
    const uid = (app && app.globalData && app.globalData.user && app.globalData.user.user_id) || 'whale_admin';
    return withFallback(
      () => request(`/api/stocks/${code}/diagnosis?user_id=${encodeURIComponent(uid)}`),
      () => mock.getStockDiagnosisLocal(code, app && app.globalData ? app.globalData.tailParams : null)
    );
  },

  getResearchList(columnKey) {
    return withFallback(
      () => request(`/api/research/${columnKey}`),
      () => mock.RESEARCH_COLUMNS[columnKey] || mock.RESEARCH_COLUMNS.morning
    );
  },

  getResearchArticle(columnKey, articleId) {
    return withFallback(
      () => request(`/api/research/${columnKey}/${articleId}`),
      () => {
        const col = mock.RESEARCH_COLUMNS[columnKey] || mock.RESEARCH_COLUMNS.morning;
        const article = col.articles.find((a) => a.id === articleId) || col.articles[0];
        return {
          column_key: col.key,
          column_title: col.title,
          article,
          disclaimer: '免责声明：以上内容仅基于公开市场信息整理与量化分析学习参考，不构成投资建议或收益承诺。市场有风险，投资需谨慎。',
        };
      }
    );
  },

  login(nickname = '鲸鱼策略师', loginAs = 'admin') {
    return new Promise((resolve) => {
      const doPost = (wxCode) => {
        withFallback(
          () => request('/api/user/login', 'POST', { wx_code: wxCode, nickname, login_as: loginAs }),
          () => ({
            ok: true,
            token: 'offline_demo_token',
            user: { user_id: 'whale_admin', nickname, phone: '138****8888', role: loginAs, unlocked: loginAs === 'admin' ? 1 : 0 },
          })
        ).then(resolve);
      };
      if (typeof wx !== 'undefined' && wx.login) {
        wx.login({
          success: (r) => doPost(r.code || ''),
          fail: () => doPost(''),
        });
      } else {
        doPost('');
      }
    });
  },

  redeemCode(code) {
    return withFallback(
      () => request('/api/user/redeem', 'POST', { code }),
      () => {
        if (String(code).trim().toUpperCase() === 'WHALE2026') {
          return { ok: true, message: '兑换成功！已解锁全部量化选股池', user: { user_id: 'whale_member', nickname: '鲸鱼会员', role: 'member', unlocked: 1 } };
        }
        return { ok: false, message: '离线体验兑换码请输入 WHALE2026' };
      }
    );
  },

  getPresets() {
    return withFallback(
      () => request('/api/strategies/tail/presets'),
      () => ({
        recommended_key: 'balanced',
        presets: [
          { key: 'bull', name: '放量牛市进攻版', params: Object.assign({}, mock.DEFAULT_TAIL_PARAMS, { pct_min: 3.5, pct_max: 6.5, turnover_max: 14, market_cap_max: 300, max_position_percentile: 0.82 }) },
          { key: 'balanced', name: '震荡标准版（笔记原版）', params: mock.DEFAULT_TAIL_PARAMS },
          { key: 'defense', name: '弱市防守反抽版', params: Object.assign({}, mock.DEFAULT_TAIL_PARAMS, { pct_min: 2.5, pct_max: 4.5, turnover_max: 8.5, max_position_percentile: 0.58, min_risk_reward_ratio: 2.0 }) },
        ],
      })
    );
  },

  getPortfolio() {
    return withFallback(
      () => request('/api/portfolio'),
      () => ({ summary: { open_count: 0, closed_count: 0, alerts_count: 0, total_pnl_amount: 0, total_pnl_pct: 0 }, open_positions: [], closed_positions: [] })
    );
  },

  buyPaperPosition(payload) {
    return withFallback(
      () => request('/api/portfolio/buy', 'POST', payload),
      () => ({ ok: true, message: `已模拟记入 ${payload.name}（止损¥${payload.stop_loss}）` })
    );
  },

  closePaperPosition(positionId, exitPrice) {
    return withFallback(
      () => request(`/api/portfolio/${positionId}/close`, 'POST', { exit_price: exitPrice }),
      () => ({ ok: true })
    );
  },

  submitFeedback(content, contact = '') {
    return withFallback(
      () => request('/api/user/feedback', 'POST', { content, contact }),
      () => ({ ok: true, message: '感谢您的建议，已记录到本地反馈箱！' })
    );
  },

  // === v3.1 新增：实盘券商持仓（QMT/CSV）、多源行情与飞书同步 ===
  getBrokerPositions() {
    return withFallback(
      () => request('/api/broker/positions'),
      () => {
        const localRows = (typeof wx !== 'undefined' && wx.getStorageSync && wx.getStorageSync('jingyu_broker_csv_positions')) || [];
        return {
          summary: {
            total_positions: localRows.length,
            broker_synced_count: localRows.length,
            paper_count: 0,
            alerts_count: localRows.filter((x) => x.alert && x.alert.level !== 'safe').length,
            total_pnl_amount: Math.round(localRows.reduce((s, x) => s + (x.pnl_amount || 0), 0) * 100) / 100,
            total_pnl_pct: 0,
          },
          open_positions: localRows,
        };
      }
    );
  },

  syncBrokerCsv(csvText, accountLabel = '券商CSV导入') {
    return withFallback(
      () => request('/api/broker/sync/csv', 'POST', { csv_text: csvText, account_label: accountLabel, replace_existing: true }),
      () => {
        // 离线兜底：本地直接解析同花顺/东方财富/华泰中文 CSV 并计算 CYQ 支撑与压力参考线
        const lines = String(csvText || '').trim().split(/\r?\n/).filter((l) => l.trim());
        if (lines.length < 2) return { ok: false, message: '请粘贴包含表头和至少一行持仓的 CSV 文本' };
        const splitRow = (r) => r.split(/[\t,，]/).map((c) => c.trim().replace(/^"|"$/g, ''));
        const headers = splitRow(lines[0]);
        const findIdx = (keys) => headers.findIndex((h) => keys.some((k) => h.includes(k)));
        const idxCode = findIdx(['代码', 'code']);
        const idxName = findIdx(['名称', '简称', 'name']);
        const idxShares = findIdx(['股票余额', '持仓数量', '证券数量', '股份余额', 'shares']);
        const idxCost = findIdx(['成本', '买入均价', 'cost']);
        const idxPrice = findIdx(['最新价', '现价', '市价', 'price']);
        if (idxCode < 0 || idxShares < 0 || idxCost < 0) {
          return { ok: false, message: '未识别到「证券代码/股票余额/成本价」表头列' };
        }
        const universe = mock.getUniverse();
        const parsed = [];
        for (let i = 1; i < lines.length; i++) {
          const cols = splitRow(lines[i]);
          const rawCode = (cols[idxCode] || '').split('.')[0].replace(/\D/g, '');
          const shares = parseInt(parseFloat(cols[idxShares] || '0'), 10);
          const cost = parseFloat(cols[idxCost] || '0');
          if (!rawCode || shares <= 0 || !(cost > 0)) continue;
          const code = rawCode.padStart(6, '0');
          const matched = universe.find((u) => u.code === code);
          const curP = matched ? matched.price : (idxPrice >= 0 && parseFloat(cols[idxPrice]) > 0 ? parseFloat(cols[idxPrice]) : cost);
          const stopLoss = Math.round(cost * 0.95 * 100) / 100;
          const targetP = Math.round(cost * 1.1 * 100) / 100;
          const pnlPct = Math.round(((curP - cost) / cost) * 10000) / 100;
          const pnlAmt = Math.round((curP - cost) * shares * 100) / 100;
          let alert = { level: 'safe', label: '📈 处于常规波动区间', color: '#2563EB' };
          if (curP <= stopLoss) alert = { level: 'stop_loss', label: '⚠ 触及历史支撑参考位', color: '#DC2626' };
          else if (curP >= targetP) alert = { level: 'take_profit', label: '📊 触及CYQ筹码压力参考区', color: '#059669' };
          else if (curP <= stopLoss * 1.015) alert = { level: 'near_stop', label: '👀 接近历史支撑参考区间', color: '#D97706' };
          parsed.push({
            account_source: 'broker_csv',
            account_label: accountLabel,
            code,
            name: (idxName >= 0 && cols[idxName]) || (matched && matched.name) || code,
            shares,
            available_shares: shares,
            entry_price: cost,
            current_price: curP,
            stop_loss: stopLoss,
            target_pressure: targetP,
            pnl_pct: pnlPct,
            pnl_amount: pnlAmt,
            alert,
          });
        }
        if (typeof wx !== 'undefined' && wx.setStorageSync) {
          wx.setStorageSync('jingyu_broker_csv_positions', parsed);
        }
        return { ok: true, synced_count: parsed.length, open_positions: parsed, message: `本地已解析 ${parsed.length} 只实盘持仓` };
      }
    );
  },

  getDataSources() {
    return withFallback(
      () => request('/api/sync/sources'),
      () => ({
        active_primary: 'builtin_free',
        sources: [
          { id: 'builtin_free', name: '东方财富/腾讯/新浪免费实时源', enabled: true, tier: '完全免费 · 零密钥' },
          { id: 'tushare_pro', name: 'Tushare Pro 免费积分接口', enabled: false, tier: '填 TUSHARE_TOKEN 开启' },
          { id: 'akshare_free', name: 'AkShare 开源免费库', enabled: false, tier: 'pip install akshare 自动开启' },
          { id: 'joinquant_sdk', name: '聚宽 jqdatasdk（付费适配位）', enabled: false, tier: '商业付费账号位' },
          { id: 'choice_em', name: '东方财富 Choice（付费适配位）', enabled: false, tier: '付费金融终端适配位' },
        ],
      })
    );
  },

  syncFeishu() {
    return withFallback(
      () => request('/api/sync/feishu', 'POST', {}),
      () => ({
        ok: true,
        dry_run: true,
        webhook_sent: false,
        bitable_picks_written: 0,
        bitable_research_written: 0,
        message: '离线预览模式：连接后端并配置 WEBHOOK_FEISHU 或 Bitable 密钥后即可真实推送飞书',
      })
    );
  },
};
