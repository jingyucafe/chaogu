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

  async addPaperPosition() {
    const app = getApp();
    const diag = this.data.diag;
    if (!diag) return;
    wx.showLoading({ title: '记入模拟持仓...' });
    try {
      if (app && !app.globalData.token) {
        const loginRes = await api.login('鲸鱼策略师');
        if (loginRes && loginRes.user) {
          app.setLogin(loginRes.user, loginRes.token);
        }
      }
      const res = await api.buyPaperPosition({
        code: diag.stock.code,
        name: diag.stock.name,
        sector: diag.stock.sector || '',
        entry_price: diag.stock.price,
        shares: 1000,
        stop_loss: diag.review.stop_loss,
        target_pressure: diag.review.chip_pressure,
        note: `尾盘8条体检${diag.review.score}分记入`,
      });
      wx.showToast({ title: (res && res.message) || '已记入模拟持仓', icon: 'success' });
    } finally {
      wx.hideLoading();
    }
  },
});
