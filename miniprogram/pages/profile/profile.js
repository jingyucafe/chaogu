const api = require('../../utils/api');

Page({
  data: {
    user: null,
    unlocked: false,
    watchlist: [],
    dataMode: 'local_engine',
    syncSummary: '',
    portfolio: null,
    showRedeem: false,
    redeemInput: '',
    showFeedback: false,
    feedbackText: '',
  },

  async onShow() {
    const app = getApp();
    this.setData({
      user: app.globalData.user,
      unlocked: app.globalData.unlocked,
      watchlist: app.globalData.watchlist || [],
      dataMode: app.globalData.dataMode || 'local_engine',
    });
    const [st, port] = await Promise.all([api.getSyncStatus(), api.getPortfolio()]);
    if (port) {
      this.setData({ portfolio: port });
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
      title: '关于鲸鱼智投',
      content: '鲸鱼智投是一套面向个人及多用户的模块化 A 股量化选股与投研分析小程序框架，内置尾盘海选4条+复选4条选股引擎、十全十美/趋势王指标及三大投研专栏。',
      showCancel: false,
    });
  },

  openSettings() {
    const app = getApp();
    wx.showModal({
      title: '系统设置',
      content: `当前模式：${app.globalData.dataMode === 'live_api' ? 'FastAPI 真后端模式' : '内置离线量化引擎'}\n如需切换真行情后端地址，请在 miniprogram/utils/config.js 修改 API_BASE。`,
      showCancel: false,
    });
  },

  noop() {},
});
