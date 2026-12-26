const api = require('../../utils/api');

Page({
  data: {
    strategyKey: 'tail',
    tradeDate: '2026-12-25',
    availableDates: ['2026-12-22', '2026-12-23', '2026-12-24', '2026-12-25'],
    dateIndex: 3,
    sortBy: 'pct',
    sortOrder: 'desc',
    unlocked: false,
    showFunnel: true,
    detail: {
      title: '尾盘量化选股',
      subtitle: '尾盘进，早盘出',
      win_rate: 83.33,
      max_gain: 3.23,
      yesterday_top: [],
      funnel: [],
      stocks: [],
      intercepted: [],
      window_notice: '',
    },
  },

  onLoad(options) {
    const key = options.key || 'tail';
    this.setData({ strategyKey: key });
  },

  onShow() {
    const app = getApp();
    this.setData({ unlocked: Boolean(app.globalData.unlocked) });
    this.loadDetail();
  },

  async loadDetail() {
    const { strategyKey, tradeDate, sortBy, sortOrder } = this.data;
    const res = await api.getStrategyDetail(strategyKey, tradeDate, sortBy, sortOrder);
    const dates = res.available_dates || this.data.availableDates;
    const idx = Math.max(0, dates.indexOf(res.trade_date || tradeDate));
    wx.setNavigationBarTitle({ title: res.title || '量化选股详情' });
    this.setData({
      detail: res,
      availableDates: dates,
      tradeDate: res.trade_date || tradeDate,
      dateIndex: idx,
    });
  },

  prevDate() {
    if (this.data.dateIndex <= 0) return;
    const idx = this.data.dateIndex - 1;
    this.setData({ dateIndex: idx, tradeDate: this.data.availableDates[idx] }, () => this.loadDetail());
  },

  nextDate() {
    if (this.data.dateIndex >= this.data.availableDates.length - 1) return;
    const idx = this.data.dateIndex + 1;
    this.setData({ dateIndex: idx, tradeDate: this.data.availableDates[idx] }, () => this.loadDetail());
  },

  onPickDate(e) {
    const idx = Number(e.detail.value);
    this.setData({ dateIndex: idx, tradeDate: this.data.availableDates[idx] }, () => this.loadDetail());
  },

  changeSort(e) {
    const field = e.currentTarget.dataset.field;
    const nextOrder = this.data.sortBy === field && this.data.sortOrder === 'desc' ? 'asc' : 'desc';
    this.setData({ sortBy: field, sortOrder: nextOrder }, () => this.loadDetail());
  },

  toggleFunnel() {
    this.setData({ showFunnel: !this.data.showFunnel });
  },

  async unlockNow() {
    const app = getApp();
    wx.showLoading({ title: '解锁中...' });
    try {
      const res = await api.login('鲸鱼策略师');
      app.setLogin(res.user, res.token);
      this.setData({ unlocked: Boolean(res.user && res.user.unlocked) });
      wx.showToast({ title: '已解锁今日完整股池', icon: 'success' });
    } finally {
      wx.hideLoading();
    }
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
  },

  goLab() {
    wx.navigateTo({ url: '/pages/strategy-lab/strategy-lab' });
  },
});
