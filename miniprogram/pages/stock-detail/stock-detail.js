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
    wx.showLoading({ title: '记入研究账本...' });
    try {
      if (app && !app.globalData.token) {
        const loginRes = await api.login('量化研究者');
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
        note: `8条因子评分${diag.review.score}分记录`,
      });
      wx.showToast({ title: (res && res.message) || '已加入研究账本', icon: 'success' });
    } finally {
      wx.hideLoading();
    }
  },
});
