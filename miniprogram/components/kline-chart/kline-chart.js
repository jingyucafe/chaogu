// 鲸鱼智投 - 原生 Canvas 2D 高清 K 线 + 十全十美 / 趋势王指标叠加组件
Component({
  properties: {
    klines: { type: Array, value: [] },
    sqsmSeries: { type: Array, value: [] },
    qswSeries: { type: Array, value: [] },
    mode: { type: String, value: 'shiquanshimei' },
    chipPressure: { type: Number, value: 0 },
    stopLoss: { type: Number, value: 0 },
  },

  observers: {
    'klines, sqsmSeries, qswSeries, mode, chipPressure, stopLoss'() {
      if (this.data.klines && this.data.klines.length > 0) {
        this.drawChart();
      }
    },
  },

  lifetimes: {
    ready() {
      if (this.data.klines && this.data.klines.length > 0) {
        this.drawChart();
      }
    },
  },

  methods: {
    drawChart() {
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
          const mode = this.data.mode;
          const n = klines.length;
          if (!n) return;

          const padL = 8;
          const padR = 46;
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
            ctx.fillText(p.toFixed(2), padL + plotW + 4, y + 3);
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

          // 趋势王：绘制半透明主升通道带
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

          // 十全十美：在 K 线下方绘制彩色信号带（红关注 / 紫减仓 / 黄离场）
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

          // 绘制 K 线实体与上下影线
          const maxVol = Math.max(...klines.map((k) => k.volume), 1);
          klines.forEach((k, i) => {
            const cx = padL + i * step + step / 2;
            const isUp = k.close >= k.open;
            const color = isUp ? '#E53935' : '#10B981';

            ctx.strokeStyle = color;
            ctx.fillStyle = color;
            ctx.lineWidth = 1.1;

            // 影线
            ctx.beginPath();
            ctx.moveTo(cx, yOf(k.high));
            ctx.lineTo(cx, yOf(k.low));
            ctx.stroke();

            // 实体
            const topY = yOf(Math.max(k.open, k.close));
            const botY = yOf(Math.min(k.open, k.close));
            const h = Math.max(1.5, botY - topY);
            ctx.fillRect(cx - candleW / 2, topY, candleW, h);

            // 成交量柱
            const vh = (k.volume / maxVol) * volHeight;
            ctx.fillStyle = isUp ? 'rgba(229,57,53,0.65)' : 'rgba(16,185,129,0.65)';
            ctx.fillRect(cx - candleW / 2, volTop + volHeight - vh, candleW, vh);
          });

          // 均线 / 趋势线叠加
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
            // 底部信号色点
            sqsm.forEach((s, i) => {
              if (s.zone === 'hold') return;
              const cx = padL + i * step + step / 2;
              ctx.fillStyle = s.color;
              ctx.beginPath();
              ctx.arc(cx, padT + kHeight + 6, 2.5, 0, Math.PI * 2);
              ctx.fill();
            });
          } else if (mode === 'qushiwang' && qsw.length === n) {
            drawLine(qsw.map((q) => q.fast), '#E83838', 1.6);
            drawLine(qsw.map((q) => q.slow), '#2563EB', 1.4);
          }

          // 日期首尾标签
          ctx.fillStyle = '#94A3B8';
          ctx.font = '10px sans-serif';
          ctx.fillText(klines[0].date, padL, height - 3);
          ctx.fillText(klines[n - 1].date, padL + plotW - 32, height - 3);
        });
    },
  },
});
