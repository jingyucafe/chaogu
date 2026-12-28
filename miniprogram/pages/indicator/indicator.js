const api = require('../../utils/api');

Page({
  data: {
    indicatorKey: 'shiquanshimei',
    overview: {
      title: '十全十美指标',
      slogan: '红色强势区 · 紫色震荡区 · 黄色观察区 · 一目了然',
      hot_stocks: [],
      guide: [],
    },
    query: '',
    searchResults: [],
    showGuide: true,
  },

  async onLoad(options) {
    const key = options.key || 'shiquanshimei';
    this.setData({ indicatorKey: key });
    const res = await api.getIndicatorOverview(key);
    wx.setNavigationBarTitle({ title: res.title || '特色指标' });
    this.setData({ overview: res });
  },

  onInput(e) {
    const query = e.detail.value;
    this.setData({ query });
    if (query.trim()) {
      this.onSearch();
    } else {
      this.setData({ searchResults: [] });
    }
  },

  async onSearch() {
    const res = await api.searchStocks(this.data.query);
    this.setData({ searchResults: res.items || [] });
  },

  toggleGuide() {
    this.setData({ showGuide: !this.data.showGuide });
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}&mode=${this.data.indicatorKey}` });
  },
});
