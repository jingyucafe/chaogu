const api = require('../../utils/api');

Page({
  data: {
    user: null,
    unlocked: false,
    watchlist: [],
    dataMode: 'local_engine',
    showFeedback: false,
    feedbackText: '',
  },

  onShow() {
    const app = getApp();
    this.setData({
      user: app.globalData.user,
      unlocked: app.globalData.unlocked,
      watchlist: app.globalData.watchlist || [],
      dataMode: app.globalData.dataMode || 'local_engine',
    });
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

    wx.showLoading({ title: '登录中...' });
    try {
      const res = await api.login('鲸鱼策略师');
      app.setLogin(res.user);
      this.setData({ user: res.user, unlocked: true });
      wx.showToast({ title: '登录成功，已解锁选股池', icon: 'success' });
    } finally {
      wx.hideLoading();
    }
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
