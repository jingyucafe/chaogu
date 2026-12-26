// 鲸鱼智投 3.0 - 原生 Canvas 2D 高清 K 线 + 十全十美 / 趋势王 + 右侧 CYQ 筹码峰 + 手指十字光标查价
Component({
  properties: {
    klines: { type: Array, value: [] },
    sqsmSeries: { type: Array, value: [] },
    qswSeries: { type: Array, value: [] },
    cyqHistogram: { type: Array, value: [] },
    mode: { type: String, value: 'shiquanshimei' },
    chipPressure: { type: Number, value: 0 },
    stopLoss: { type: Number, value: 0 },
  },

  data: {
    activeBar: null,
  },

  observers: {
    'klines, sqsmSeries, qswSeries, cyqHistogram, mode, chipPressure, stopLoss'() {
      if (this.data.klines && this.data.klines.length > 0) {
        this.drawChart(-1);
      }
    },
  },

  lifetimes: {
    ready() {
      this._layout = null;
      if (this.data.klines && this.data.klines.length > 0) {
        this.drawChart(-1);
      }
    },
  },

  methods: {
    onTouch(e) {
      if (!this._layout || !e.touches || !e.touches.length) return;
      const touchX = e.touches[0].x;
      const { padL, step, n } = this._layout;
      const idx = Math.max(0, Math.min(n - 1, Math.floor((touchX - padL) / step)));
      const k = this.data.klines[idx];
      if (!k) return;
      const sq = (this.data.sqsmSeries || [])[idx];
      const qw = (this.data.qswSeries || [])[idx];
      const sigLabel = this.data.mode === 'shiquanshimei' ? (sq ? sq.label : '') : (qw ? qw.label : '');
      const sigColor = this.data.mode === 'shiquanshimei' ? (sq ? sq.color : '#E53935') : (qw ? qw.color : '#E53935');
      this.setData({
        activeBar: {
          date: k.date,
          open: k.open,
          high: k.high,
          low: k.low,
          close: k.close,
          pct: k.pct,
          sigLabel,
          sigColor,
        },
      });
      this.drawChart(idx);
    },

    onTouchEnd() {
      this.setData({ activeBar: null });
      this.drawChart(-1);
    },

    drawChart(activeIdx = -1) {
      const query = this.createSelectorQuery();
      query
        .select('#klineCanvas')
        .fields({ node: true, size: true })
        .exec((res) => {
          if (!res || !res[0] || !res[0].node) return;
          const canvas = res[0].node;
          const width = res[0].width;
          const height = res[0].height;
          const dpr = wx.getWindowInfo ? wx.getWindowInfo().pixelRatio : 2;

          canvas.width = width * dpr;
          canvas.height = height * dpr;
          const ctx = canvas.getContext('2d');
          ctx.scale(dpr, dpr);
          ctx.clearRect(0, 0, width, height);

          const klines = this.data.klines;
          const sqsm = this.data.sqsmSeries || [];
          const qsw = this.data.qswSeries || [];
          const cyqHist = this.data.cyqHistogram || [];
          const mode = this.data.mode;
          const n = klines.length;
          if (!n) return;

          const padL = 8;
          const hasCyq = cyqHist.length > 0;
          const padR = hasCyq ? 58 : 46;
          const padT = 12;
          const kHeight = height * 0.68;
          const volTop = kHeight + 18;
          const volHeight = height - volTop - 16;
          const plotW = width - padL - padR;

          let maxP = Math.max(...klines.map((k) => k.high));
          let minP = Math.min(...klines.map((k) => k.low));
          if (this.data.chipPressure > 0) maxP = Math.max(maxP, this.data.chipPressure);
          if (this.data.stopLoss > 0) minP = Math.min(minP, this.data.stopLoss);
          if (mode === 'qushiwang' && qsw.length === n) {
            maxP = Math.max(maxP, ...qsw.map((q) => q.upper));
            minP = Math.min(minP, ...qsw.map((q) => q.lower));
          }
          const range = Math.max(maxP - minP, 0.01);
          maxP += range * 0.06;
          minP -= range * 0.06;

          const yOf = (p) => padT + ((maxP - p) / (maxP - minP)) * kHeight;
          const step = plotW / n;
          const candleW = Math.max(3, step * 0.62);
          this._layout = { padL, step, n };

          // 网格线与右侧价格刻度
          ctx.strokeStyle = '#F1F5F9';
          ctx.lineWidth = 1;
          ctx.fillStyle = '#94A3B8';
          ctx.font = '10px sans-serif';
          for (let g = 0; g <= 3; g++) {
            const p = maxP - ((maxP - minP) * g) / 3;
            const y = yOf(p);
            ctx.beginPath();
            ctx.moveTo(padL, y);
            ctx.lineTo(padL + plotW, y);
            ctx.stroke();
            if (!hasCyq) ctx.fillText(p.toFixed(2), padL + plotW + 4, y + 3);
          }

          // 筹码压力位与建议止损位虚线
          const drawDashLine = (price, color) => {
            if (!price || price <= 0) return;
            const y = yOf(price);
            ctx.save();
            ctx.setLineDash([4, 3]);
            ctx.strokeStyle = color;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(padL, y);
            ctx.lineTo(padL + plotW, y);
            ctx.stroke();
            ctx.restore();
          };
          drawDashLine(this.data.chipPressure, 'rgba(220,38,38,0.55)');
          drawDashLine(this.data.stopLoss, 'rgba(5,150,105,0.6)');

          // 趋势王通道带
          if (mode === 'qushiwang' && qsw.length === n) {
            ctx.fillStyle = 'rgba(249, 115, 22, 0.10)';
            ctx.beginPath();
            qsw.forEach((q, i) => {
              const x = padL + i * step + step / 2;
              if (i === 0) ctx.moveTo(x, yOf(q.upper));
              else ctx.lineTo(x, yOf(q.upper));
            });
            for (let i = n - 1; i >= 0; i--) {
              const x = padL + i * step + step / 2;
              ctx.lineTo(x, yOf(qsw[i].lower));
            }
            ctx.closePath();
            ctx.fill();
          }

          // 十全十美色带
          if (mode === 'shiquanshimei' && sqsm.length === n) {
            sqsm.forEach((s, i) => {
              if (s.zone === 'hold') return;
              const x = padL + i * step;
              ctx.fillStyle =
                s.zone === 'buy'
                  ? 'rgba(232, 56, 56, 0.12)'
                  : s.zone === 'reduce'
                  ? 'rgba(139, 92, 246, 0.14)'
                  : 'rgba(245, 158, 11, 0.15)';
              ctx.fillRect(x, padT, step, kHeight);
            });
          }

          // 绘制 K 线实体与成交量
          const maxVol = Math.max(...klines.map((k) => k.volume), 1);
          klines.forEach((k, i) => {
            const cx = padL + i * step + step / 2;
            const isUp = k.close >= k.open;
            const color = isUp ? '#E53935' : '#10B981';

            ctx.strokeStyle = color;
            ctx.fillStyle = color;
            ctx.lineWidth = 1.1;
            ctx.beginPath();
            ctx.moveTo(cx, yOf(k.high));
            ctx.lineTo(cx, yOf(k.low));
            ctx.stroke();

            const topY = yOf(Math.max(k.open, k.close));
            const botY = yOf(Math.min(k.open, k.close));
            ctx.fillRect(cx - candleW / 2, topY, candleW, Math.max(1.5, botY - topY));

            const vh = (k.volume / maxVol) * volHeight;
            ctx.fillStyle = isUp ? 'rgba(229,57,53,0.65)' : 'rgba(16,185,129,0.65)';
            ctx.fillRect(cx - candleW / 2, volTop + volHeight - vh, candleW, vh);
          });

          // 均线 / 趋势线
          const drawLine = (arr, color, lw = 1.4) => {
            ctx.strokeStyle = color;
            ctx.lineWidth = lw;
            ctx.beginPath();
            arr.forEach((val, i) => {
              const x = padL + i * step + step / 2;
              const y = yOf(val);
              if (i === 0) ctx.moveTo(x, y);
              else ctx.lineTo(x, y);
            });
            ctx.stroke();
          };

          if (mode === 'shiquanshimei' && sqsm.length === n) {
            drawLine(sqsm.map((s) => s.ma5), '#2563EB', 1.3);
            drawLine(sqsm.map((s) => s.ma10), '#F59E0B', 1.2);
            drawLine(sqsm.map((s) => s.ma20), '#8B5CF6', 1.2);
          } else if (mode === 'qushiwang' && qsw.length === n) {
            drawLine(qsw.map((q) => q.fast), '#E83838', 1.6);
            drawLine(qsw.map((q) => q.slow), '#2563EB', 1.4);
          }

          // 右侧真实 CYQ 筹码分布柱状图
          if (hasCyq) {
            const chipLeft = padL + plotW + 4;
            const chipMaxW = padR - 8;
            cyqHist.forEach((b) => {
              const y = yOf(b.price);
              if (y < padT || y > padT + kHeight) return;
              ctx.fillStyle = b.is_profit ? 'rgba(229,57,53,0.65)' : 'rgba(59,130,246,0.55)';
              ctx.fillRect(chipLeft, y - 2, Math.max(2, b.weight * chipMaxW), 3.6);
            });
          }

          // 手指十字光标（查价准星）
          if (activeIdx >= 0 && activeIdx < n) {
            const k = klines[activeIdx];
            const cx = padL + activeIdx * step + step / 2;
            const cy = yOf(k.close);
            ctx.save();
            ctx.setLineDash([3, 3]);
            ctx.strokeStyle = '#334155';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(cx, padT);
            ctx.lineTo(cx, volTop + volHeight);
            ctx.moveTo(padL, cy);
            ctx.lineTo(padL + plotW, cy);
            ctx.stroke();
            ctx.restore();
            ctx.fillStyle = '#E53935';
            ctx.beginPath();
            ctx.arc(cx, cy, 3.5, 0, Math.PI * 2);
            ctx.fill();
          }

          // 日期首尾标签
          ctx.fillStyle = '#94A3B8';
          ctx.font = '10px sans-serif';
          ctx.fillText(klines[0].date, padL, height - 3);
          ctx.fillText(klines[n - 1].date, padL + plotW - 36, height - 3);
        });
    },
  },
});
