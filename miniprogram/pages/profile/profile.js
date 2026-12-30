const api = require('../../utils/api');

const SAMPLE_BROKER_CSV = '证券代码,证券名称,股票余额,可用余额,参考成本价,最新价\n000795,英洛华,2000,2000,11.20,13.68\n300750,宁德时代,200,200,248.00,262.50\n002475,立讯精密,1000,1000,38.40,36.10';

Page({
  data: {
    user: null,
    unlocked: false,
    watchlist: [],
    dataMode: 'local_engine',
    syncSummary: '',
    feishuSummary: '',
    portfolio: null,
    brokerSummary: null,
    brokerPositions: [],
    dataSources: [],
    showRedeem: false,
    redeemInput: '',
    showFeedback: false,
    feedbackText: '',
    showBrokerCsv: false,
    csvInput: '',
    csvLabel: '同花顺/东财CSV',
  },

  async onShow() {
    const app = getApp();
    this.setData({
      user: app.globalData.user,
      unlocked: app.globalData.unlocked,
      watchlist: app.globalData.watchlist || [],
      dataMode: app.globalData.dataMode || 'local_engine',
    });
    const [st, port, brokerRes, srcRes] = await Promise.all([
      api.getSyncStatus(),
      api.getPortfolio(),
      api.getBrokerPositions(),
      api.getDataSources(),
    ]);
    if (port) {
      this.setData({ portfolio: port });
    }
    if (brokerRes) {
      const onlyExternal = (brokerRes.open_positions || []).filter((p) => p.account_source !== 'paper_sim');
      this.setData({
        brokerSummary: brokerRes.summary || null,
        brokerPositions: onlyExternal,
      });
    }
    if (srcRes && srcRes.sources) {
      this.setData({ dataSources: srcRes.sources });
    }
    if (st && st.data_source === 'eastmoney_live') {
      this.setData({
        dataMode: 'live_api',
        syncSummary: `🟢 已连实盘行情池（${st.stock_pool_size}只A股）· 定时调度运行中`,
      });
    } else if (st && st.data_source === 'demo_snapshot') {
      this.setData({
        dataMode: 'live_api',
        syncSummary: '🟡 已连后端（当前处于演示兜底数据）',
      });
    }
  },

  async triggerLiveSync() {
    wx.showLoading({ title: '正在拉取实时数据...' });
    try {
      const res = await api.syncNow('all');
      if (res && res.ok) {
        const tailCnt = res.results && res.results.tail ? res.results.tail.count : 0;
        this.setData({ syncSummary: `✅ 刚刚同步完成：尾盘精选 ${tailCnt} 只，快讯与研报已更新` });
        wx.showToast({ title: '实时数据同步成功', icon: 'success' });
      } else {
        wx.showToast({ title: '仅管理员可执行全市场同步', icon: 'none' });
      }
    } finally {
      wx.hideLoading();
    }
  },

  async triggerFeishuSync() {
    wx.showLoading({ title: '正在同步至飞书...' });
    try {
      const res = await api.syncFeishu();
      if (res && res.ok) {
        const msg = res.dry_run
          ? '🟡 飞书预演成功（后端 .env 填入 WEBHOOK_FEISHU 或 Bitable 密钥后即真实推送）'
          : `✅ 已同步飞书：卡片${res.webhook_sent ? '已发' : '未配'}｜选股${res.bitable_picks_written || 0}行｜复盘${res.bitable_research_written || 0}篇`;
        this.setData({ feishuSummary: msg });
        wx.showToast({ title: res.dry_run ? '预演通过，待填密钥' : '飞书同步成功', icon: 'success' });
      } else {
        wx.showToast({ title: '仅管理员可触发飞书同步', icon: 'none' });
      }
    } catch (e) {
      wx.showToast({ title: e.message || '飞书同步失败', icon: 'none' });
    } finally {
      wx.hideLoading();
    }
  },

  openBrokerCsv() {
    this.setData({ showBrokerCsv: true });
  },

  closeBrokerCsv() {
    this.setData({ showBrokerCsv: false });
  },

  onCsvInput(e) {
    this.setData({ csvInput: e.detail.value });
  },

  fillSampleCsv() {
    this.setData({ csvInput: SAMPLE_BROKER_CSV });
  },

  async submitBrokerCsv() {
    const txt = (this.data.csvInput || '').trim();
    if (!txt) {
      wx.showToast({ title: '请先粘贴券商持仓 CSV 文本', icon: 'none' });
      return;
    }
    const app = getApp();
    wx.showLoading({ title: '解析持仓与测算CYQ...' });
    try {
      if (app && !app.globalData.token) {
        const loginRes = await api.login('鲸鱼策略师');
        if (loginRes && loginRes.user) {
          app.setLogin(loginRes.user, loginRes.token);
          this.setData({ user: loginRes.user, unlocked: Boolean(loginRes.user.unlocked) });
        }
      }
      const res = await api.syncBrokerCsv(txt, this.data.csvLabel);
      if (res && res.ok) {
        const brokerRes = await api.getBrokerPositions();
        const onlyExternal = ((brokerRes && brokerRes.open_positions) || []).filter((p) => p.account_source !== 'paper_sim');
        this.setData({
          showBrokerCsv: false,
          brokerSummary: (brokerRes && brokerRes.summary) || null,
          brokerPositions: onlyExternal,
        });
        wx.showToast({ title: `已同步 ${res.synced_count || onlyExternal.length} 只持仓`, icon: 'success' });
      } else {
        wx.showToast({ title: (res && res.message) || 'CSV 解析失败', icon: 'none' });
      }
    } catch (e) {
      wx.showToast({ title: e.message || '导入失败', icon: 'none' });
    } finally {
      wx.hideLoading();
    }
  },

  async handleAuth() {
    const app = getApp();
    if (this.data.user) {
      wx.showModal({
        title: '退出登录',
        content: '退出后每日选股列表将恢复锁定预览状态，确定退出吗？',
        success: (res) => {
          if (res.confirm) {
            app.logout();
            this.setData({ user: null, unlocked: false });
          }
        },
      });
      return;
    }

    wx.showLoading({ title: '微信登录中...' });
    try {
      const res = await api.login('鲸鱼策略师');
      app.setLogin(res.user, res.token);
      this.setData({ user: res.user, unlocked: Boolean(res.user && res.user.unlocked) });
      const port = await api.getPortfolio();
      if (port) this.setData({ portfolio: port });
      wx.showToast({ title: res.user && res.user.unlocked ? '登录成功，已解锁选股池' : '登录成功，可用兑换码解锁VIP', icon: 'success' });
    } finally {
      wx.hideLoading();
    }
  },

  openRedeem() {
    this.setData({ showRedeem: true });
  },

  closeRedeem() {
    this.setData({ showRedeem: false, redeemInput: '' });
  },

  onRedeemInput(e) {
    this.setData({ redeemInput: e.detail.value });
  },

  async submitRedeem() {
    const code = (this.data.redeemInput || '').trim();
    if (!code) {
      wx.showToast({ title: '请输入兑换码', icon: 'none' });
      return;
    }
    const app = getApp();
    wx.showLoading({ title: '校验兑换码...' });
    try {
      if (app && !app.globalData.token) {
        const loginRes = await api.login('鲸鱼会员', 'member');
        if (loginRes && loginRes.user) {
          app.setLogin(loginRes.user, loginRes.token);
        }
      }
      const res = await api.redeemCode(code);
      if (res && res.ok) {
        if (res.user && app) {
          app.setLogin(res.user, app.globalData.token);
        }
        this.setData({
          user: (res && res.user) || this.data.user,
          unlocked: true,
          showRedeem: false,
          redeemInput: '',
        });
        wx.showToast({ title: res.message || '兑换解锁成功', icon: 'success' });
      } else {
        wx.showToast({ title: (res && res.message) || '兑换码无效或已用完', icon: 'none' });
      }
    } finally {
      wx.hideLoading();
    }
  },

  async closePaperPos(e) {
    const id = Number(e.currentTarget.dataset.id);
    const name = e.currentTarget.dataset.name;
    const price = Number(e.currentTarget.dataset.price);
    wx.showModal({
      title: '模拟平仓结算',
      content: `确定按当前参考价 ¥${price} 平仓 ${name} 吗？`,
      success: async (r) => {
        if (!r.confirm) return;
        await api.closePaperPosition(id, price);
        const port = await api.getPortfolio();
        this.setData({ portfolio: port });
        wx.showToast({ title: '已平仓结算', icon: 'success' });
      },
    });
  },

  goLab() {
    wx.navigateTo({ url: '/pages/strategy-lab/strategy-lab' });
  },

  onWatchlistReorder(e) {
    const nextList = (e.detail && e.detail.items) || [];
    const app = getApp();
    if (app && app.setWatchlist) {
      app.setWatchlist(nextList);
    }
    this.setData({ watchlist: nextList });
  },

  onWatchlistSelect(e) {
    const code = e.detail && e.detail.code;
    if (code) {
      wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
    }
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
  },

  openFeedback() {
    this.setData({ showFeedback: true });
  },

  closeFeedback() {
    this.setData({ showFeedback: false });
  },

  onFeedbackInput(e) {
    this.setData({ feedbackText: e.detail.value });
  },

  async submitFeedback() {
    if (!this.data.feedbackText.trim()) {
      wx.showToast({ title: '请先输入建议内容', icon: 'none' });
      return;
    }
    const res = await api.submitFeedback(this.data.feedbackText.trim());
    this.setData({ showFeedback: false, feedbackText: '' });
    wx.showToast({ title: res.message || '提交成功', icon: 'success' });
  },

  openAbout() {
    wx.showModal({
      title: '关于鲸鱼看盘笔记与免责声明',
      content: '鲸鱼看盘笔记是一款面向个人学习的技术指标计算与公开市场数据复盘记录工具，提供量化条件筛选公式、CYQ 筹码分布算法与历史复盘笔记功能。本工具不提供任何证券投资咨询、荐股或买卖建议，请自主决策、理性研究。',
      showCancel: false,
    });
  },

  openSettings() {
    const app = getApp();
    wx.showModal({
      title: '数据模式说明',
      content: `当前模式：${app.globalData.dataMode === 'live_api' ? '已连接远程数据服务' : '内置离线公式计算引擎'}\n本工具所有计算公式均可在离线状态下独立演练，公开数据仅作学习研究参考。`,
      showCancel: false,
    });
  },

  noop() {},
});
