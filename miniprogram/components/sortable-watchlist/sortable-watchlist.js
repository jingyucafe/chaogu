/**
 * <sortable-watchlist> 原生微信小程序拖拽排序列表组件
 * 灵感源自 clauderic/dnd-kit (@dnd-kit/dom/sortable + OptimisticSortingPlugin)：
 * - 独立拖拽手柄触发（catch:touchmove 不劫持正常页面上下滚动）
 * - 拖起时轻触觉反馈 + 卡片浮起微放大（scale 1.025）+ 柔和悬浮投影
 * - 相邻项实时预测性让位（translate3d ±rowHeight + 230ms ease-out-quart）
 * - 两段式自然落位：松手后平滑滑入目标槽位（170ms ease-out-expo），再无感提交新序，杜绝双偏移跳闪
 */
const { haptic } = require('../../utils/bezier-easing');

Component({
  options: {
    styleIsolation: 'apply-shared',
  },

  properties: {
    items: {
      type: Array,
      value: [],
    },
    rowHeightPx: {
      type: Number,
      value: 58,
    },
  },

  data: {
    draggingIndex: -1,
    targetIndex: -1,
    dragOffsetY: 0,
    measuredRowH: 58,
    dropping: false,
    settling: false,
  },

  lifetimes: {
    detached() {
      if (this._dropTimer) clearTimeout(this._dropTimer);
      if (this._settleTimer) clearTimeout(this._settleTimer);
    },
  },

  methods: {
    onDragStart(e) {
      if (this.data.dropping) return;
      const idx = Number(e.currentTarget.dataset.index);
      if (Number.isNaN(idx) || !e.touches || !e.touches[0]) return;
      if ((this.data.items || []).length < 2) return;

      this._startY = e.touches[0].clientY;
      haptic('medium');

      const query = this.createSelectorQuery();
      query.select('.sw-item').boundingClientRect((rect) => {
        const rowH = (rect && rect.height) ? rect.height : this.data.rowHeightPx;
        this.setData({
          measuredRowH: rowH,
          draggingIndex: idx,
          targetIndex: idx,
          dragOffsetY: 0,
          dropping: false,
          settling: false,
        });
      }).exec();
    },

    onDragMove(e) {
      const { draggingIndex, measuredRowH, items, dropping } = this.data;
      if (draggingIndex < 0 || dropping || !e.touches || !e.touches[0]) return;

      const deltaY = e.touches[0].clientY - this._startY;
      const maxIdx = items.length - 1;
      const shiftSlots = Math.round(deltaY / Math.max(measuredRowH, 40));
      const nextTarget = Math.max(0, Math.min(maxIdx, draggingIndex + shiftSlots));

      if (nextTarget !== this.data.targetIndex) {
        haptic('light');
      }

      const minY = -draggingIndex * measuredRowH - 12;
      const maxY = (maxIdx - draggingIndex) * measuredRowH + 12;
      const clampedY = Math.max(minY, Math.min(maxY, deltaY));

      this.setData({
        dragOffsetY: clampedY,
        targetIndex: nextTarget,
      });
    },

    onDragEnd() {
      const { draggingIndex, targetIndex, measuredRowH, items, dropping } = this.data;
      if (draggingIndex < 0 || dropping) return;

      const finalOffsetY = (targetIndex - draggingIndex) * measuredRowH;
      const moved = draggingIndex !== targetIndex && targetIndex >= 0 && targetIndex < items.length;

      // 第一段：平滑落入目标槽位（复刻 dnd-kit dropAnimation）
      this.setData({
        dropping: true,
        dragOffsetY: finalOffsetY,
      });

      this._dropTimer = setTimeout(() => {
        if (moved) {
          const nextList = items.slice();
          const [picked] = nextList.splice(draggingIndex, 1);
          nextList.splice(targetIndex, 0, picked);
          haptic('light');
          // 第二段：短暂关闭过渡提交数组新序，避免 wx:key 节点二次偏移闪烁
          this.setData({
            settling: true,
            dropping: false,
            draggingIndex: -1,
            targetIndex: -1,
            dragOffsetY: 0,
          });
          this.triggerEvent('reorder', { items: nextList, from: draggingIndex, to: targetIndex });
          this._settleTimer = setTimeout(() => {
            this.setData({ settling: false });
          }, 48);
        } else {
          this.setData({
            dropping: false,
            draggingIndex: -1,
            targetIndex: -1,
            dragOffsetY: 0,
          });
        }
      }, 175);
    },

    onItemTap(e) {
      if (this.data.draggingIndex >= 0 || this.data.dropping) return;
      const code = e.currentTarget.dataset.code;
      this.triggerEvent('select', { code });
    },
  },
});
