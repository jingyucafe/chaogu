const api = require('../../utils/api');
const { haptic } = require('../../utils/bezier-easing');

Page({
  data: {
    code: '000795',
    mode: 'shiquanshimei',
    diag: null,
    inWatchlist: false,
    wlPop: false,
    copyStatus: 'idle',
    paperStatus: 'idle',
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

  onUnload() {
    if (this._copyTimer) clearTimeout(this._copyTimer);
    if (this._paperTimer) clearTimeout(this._paperTimer);
    if (this._wlTimer) clearTimeout(this._wlTimer);
  },

  switchMode(e) {
    const mode = e.currentTarget.dataset.mode;
    if (mode === this.data.mode) return;
    haptic('light');
    this.setData({ mode });
  },

  copyStockCode() {
    const diag = this.data.diag;
    if (!diag || !diag.stock) return;
    const text = `${diag.stock.code} ${diag.stock.name}`;
    wx.setClipboardData({
      data: diag.stock.code,
      success: () => {
        haptic('light');
        this.setData({ copyStatus: 'success' });
        wx.showToast({ title: `已复制 ${text}`, icon: 'none' });
        if (this._copyTimer) clearTimeout(this._copyTimer);
        this._copyTimer = setTimeout(() => {
          this.setData({ copyStatus: 'idle' });
        }, 1600);
      },
    });
  },

  toggleWatchlist() {
    const app = getApp();
    if (!app || !this.data.diag) return;
    haptic('medium');
    const inWatchlist = app.toggleLocalWatchlist(this.data.diag.stock);
    this.setData({ inWatchlist, wlPop: true });
    if (this._wlTimer) clearTimeout(this._wlTimer);
    this._wlTimer = setTimeout(() => this.setData({ wlPop: false }), 380);
    wx.showToast({ title: inWatchlist ? '已加入自选观察' : '已移出自选观察', icon: 'none' });
  },

  async addPaperPosition() {
    const app = getApp();
    const diag = this.data.diag;
    if (!diag || this.data.paperStatus === 'loading') return;
    this.setData({ paperStatus: 'loading' });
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
      haptic('medium');
      this.setData({ paperStatus: 'success' });
      wx.showToast({ title: (res && res.message) || '已加入研究账本', icon: 'none' });
      if (this._paperTimer) clearTimeout(this._paperTimer);
      this._paperTimer = setTimeout(() => {
        this.setData({ paperStatus: 'idle' });
      }, 1800);
    } catch (e) {
      this.setData({ paperStatus: 'idle' });
      wx.showToast({ title: '记入失败，请重试', icon: 'none' });
    }
  },
});
