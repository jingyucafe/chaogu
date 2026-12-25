const api = require('../../utils/api');

Page({
  data: {
    query: '',
    items: [],
  },

  onLoad() {
    this.doSearch('');
  },

  onInput(e) {
    const query = e.detail.value;
    this.setData({ query });
    this.doSearch(query);
  },

  clearInput() {
    this.setData({ query: '' });
    this.doSearch('');
  },

  async doSearch(q) {
    const res = await api.searchStocks(q);
    this.setData({ items: res.items || [] });
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
  },
});
