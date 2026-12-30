const api = require('../../utils/api');
const { haptic } = require('../../utils/bezier-easing');

function enrichFunnelBars(funnel) {
  const list = Array.isArray(funnel) ? funnel : [];
  if (!list.length) return [];
  const maxCount = Math.max(1, Number(list[0].count) || 1);
  return list.map((item, idx) => {
    const c = Math.max(0, Number(item.count) || 0);
    // 对全市场5000→6只的跨数量级漏斗采用对数感知比例，保证每级都有清晰视觉阶梯
    const ratio = idx === 0
      ? 100
      : Math.max(8, Math.min(96, Math.round((Math.log10(c + 1) / Math.log10(maxCount + 1)) * 100)));
    return Object.assign({}, item, { pctWidth: ratio });
  });
}

Page({
  data: {
    strategyKey: 'tail',
    tradeDate: '2026-12-25',
    availableDates: ['2026-12-22', '2026-12-23', '2026-12-24', '2026-12-25'],
    dateIndex: 3,
    sortBy: 'pct',
    sortOrder: 'desc',
    unlocked: true,
    showFunnel: true,
    funnelWithPct: [],
    detail: {
      title: '尾盘条件筛选模型',
      subtitle: '量价多因子条件统计',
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
    this.setData({ unlocked: true });
    this.loadDetail();
  },

  async loadDetail() {
    const { strategyKey, tradeDate, sortBy, sortOrder } = this.data;
    const res = await api.getStrategyDetail(strategyKey, tradeDate, sortBy, sortOrder);
    const dates = res.available_dates || this.data.availableDates;
    const idx = Math.max(0, dates.indexOf(res.trade_date || tradeDate));
    wx.setNavigationBarTitle({ title: res.title || '条件模型详情' });
    this.setData({
      detail: res,
      funnelWithPct: enrichFunnelBars(res.funnel),
      availableDates: dates,
      tradeDate: res.trade_date || tradeDate,
      dateIndex: idx,
    });
  },

  prevDate() {
    if (this.data.dateIndex <= 0) return;
    haptic('light');
    const idx = this.data.dateIndex - 1;
    this.setData({ dateIndex: idx, tradeDate: this.data.availableDates[idx] }, () => this.loadDetail());
  },

  nextDate() {
    if (this.data.dateIndex >= this.data.availableDates.length - 1) return;
    haptic('light');
    const idx = this.data.dateIndex + 1;
    this.setData({ dateIndex: idx, tradeDate: this.data.availableDates[idx] }, () => this.loadDetail());
  },

  onPickDate(e) {
    haptic('light');
    const idx = Number(e.detail.value);
    this.setData({ dateIndex: idx, tradeDate: this.data.availableDates[idx] }, () => this.loadDetail());
  },

  changeSort(e) {
    haptic('light');
    const field = e.currentTarget.dataset.field;
    const nextOrder = this.data.sortBy === field && this.data.sortOrder === 'desc' ? 'asc' : 'desc';
    this.setData({ sortBy: field, sortOrder: nextOrder }, () => this.loadDetail());
  },

  toggleFunnel() {
    haptic('light');
    this.setData({ showFunnel: !this.data.showFunnel });
  },

  async unlockNow() {
    const app = getApp();
    wx.showLoading({ title: '加载中...' });
    try {
      const res = await api.login('鲸鱼策略师');
      app.setLogin(res.user, res.token);
      this.setData({ unlocked: Boolean(res.user && res.user.unlocked) });
      wx.showToast({ title: '已同步个人账号', icon: 'success' });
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
