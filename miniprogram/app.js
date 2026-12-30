const config = require('./utils/config');

// 鲸鱼看盘笔记 - 全局入口与用户态管理
App({
  globalData: {
    brandName: '鲸鱼看盘笔记',
    brandSlogan: '公开数据指标学习 · 量化模型笔记',
    user: null,
    token: '',
    unlocked: true,
    watchlist: [],
    tailParams: null,
    dataMode: 'connecting',
  },

  onLaunch() {
    if (config.CLOUD_ENV && typeof wx !== 'undefined' && wx.cloud) {
      try {
        wx.cloud.init({ env: config.CLOUD_ENV, traceUser: true });
      } catch (e) {
        // 忽略低版本基础库异常
      }
    }
    try {
      const savedUser = wx.getStorageSync('jy_user');
      const savedToken = wx.getStorageSync('jy_token');
      const savedUnlocked = wx.getStorageSync('jy_unlocked');
      const savedWatchlist = wx.getStorageSync('jy_watchlist');
      const savedParams = wx.getStorageSync('jy_tail_params');

      if (savedUser) this.globalData.user = savedUser;
      if (savedToken) this.globalData.token = savedToken;
      if (savedUnlocked) this.globalData.unlocked = true;
      if (Array.isArray(savedWatchlist)) this.globalData.watchlist = savedWatchlist;
      if (savedParams) this.globalData.tailParams = savedParams;
    } catch (e) {
      // 忽略存储读取异常
    }
  },

  setLogin(user, token = '') {
    this.globalData.user = user;
    if (token) {
      this.globalData.token = token;
      wx.setStorageSync('jy_token', token);
    }
    this.globalData.unlocked = Boolean(user && user.unlocked);
    wx.setStorageSync('jy_user', user);
    wx.setStorageSync('jy_unlocked', this.globalData.unlocked);
  },

  logout() {
    this.globalData.user = null;
    this.globalData.token = '';
    this.globalData.unlocked = false;
    wx.removeStorageSync('jy_user');
    wx.removeStorageSync('jy_token');
    wx.removeStorageSync('jy_unlocked');
  },

  setTailParams(params) {
    this.globalData.tailParams = params;
    wx.setStorageSync('jy_tail_params', params);
  },

  toggleLocalWatchlist(stock) {
    const list = this.globalData.watchlist || [];
    const idx = list.findIndex((item) => item.code === stock.code);
    let inWatchlist = false;
    if (idx >= 0) {
      list.splice(idx, 1);
      inWatchlist = false;
    } else {
      list.unshift({
        code: stock.code,
        name: stock.name,
        price: stock.price,
        pct: stock.pct,
        sector: stock.sector || '',
        added_at: new Date().toLocaleDateString(),
      });
      inWatchlist = true;
    }
    this.globalData.watchlist = list;
    wx.setStorageSync('jy_watchlist', list);
    return inWatchlist;
  },

  setWatchlist(list) {
    const clean = Array.isArray(list) ? list : [];
    this.globalData.watchlist = clean;
    wx.setStorageSync('jy_watchlist', clean);
  },

  isInWatchlist(code) {
    return (this.globalData.watchlist || []).some((item) => item.code === code);
  },
});
