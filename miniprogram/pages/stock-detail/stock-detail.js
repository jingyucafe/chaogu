const api = require('../../utils/api');

Page({
  data: {
    code: '000795',
    mode: 'shiquanshimei',
    diag: null,
    inWatchlist: false,
  },

  async onLoad(options) {
    const code = options.code || '000795';
    const mode = options.mode || 'shiquanshimei';
    const app = getApp();
    this.setData({
      code,
      mode,
      inWatchlist: app ? app.isInWatchlist(code) : false,
    });
    const diag = await api.getStockDiagnosis(code);
    wx.setNavigationBarTitle({ title: `${diag.stock.name} (${diag.stock.code})` });
    this.setData({ diag });
  },

  switchMode(e) {
    const mode = e.currentTarget.dataset.mode;
    this.setData({ mode });
  },

  toggleWatchlist() {
    const app = getApp();
    if (!app || !this.data.diag) return;
    const inWatchlist = app.toggleLocalWatchlist(this.data.diag.stock);
    this.setData({ inWatchlist });
    wx.showToast({ title: inWatchlist ? '已加入自选股' : '已移出自选股', icon: 'none' });
  },
});
