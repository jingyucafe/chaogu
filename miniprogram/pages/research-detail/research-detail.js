const api = require('../../utils/api');

Page({
  data: {
    columnTitle: '',
    article: null,
    disclaimer: '',
  },

  async onLoad(options) {
    const key = options.key || 'morning';
    const id = options.id || '';
    const res = await api.getResearchArticle(key, id);
    wx.setNavigationBarTitle({ title: res.column_title || '投研详情' });
    this.setData({
      columnTitle: res.column_title || '',
      article: res.article || null,
      disclaimer: res.disclaimer || '',
    });
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    if (code) {
      wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
    }
  },
});
