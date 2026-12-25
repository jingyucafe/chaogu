const api = require('../../utils/api');

Page({
  data: {
    columnKey: 'morning',
    column: null,
  },

  async onLoad(options) {
    const key = options.key || 'morning';
    this.setData({ columnKey: key });
    const col = await api.getResearchList(key);
    wx.setNavigationBarTitle({ title: col.title || '投研专栏' });
    this.setData({ column: col });
  },

  goArticle(e) {
    const id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: `/pages/research-detail/research-detail?key=${this.data.columnKey}&id=${id}` });
  },
});
