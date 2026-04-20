let dashboardState = null;
let scoreChart = null;
let priceChart = null;

async function fetchDashboard(forceRefresh = false) {
  const res = await fetch(`/api/dashboard${forceRefresh ? '?refresh=1' : ''}`);
  if (!res.ok) throw new Error('dashboard fetch failed');
  dashboardState = await res.json();
  renderDashboard();
}

function formatNumber(value) {
  return new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 }).format(value ?? 0);
}

function renderDashboard() {
  if (!dashboardState) return;
  document.getElementById('generatedAt').textContent = new Date(dashboardState.generated_at).toLocaleString('zh-CN');

  const overview = dashboardState.market_overview;
  document.getElementById('summaryCards').innerHTML = [
    { label: '跟踪币种', value: overview.tracked_symbols },
    { label: '偏多数量', value: overview.bullish_count },
    { label: '偏空数量', value: overview.bearish_count },
    { label: '市场偏向', value: overview.market_bias },
  ].map((item) => `
    <div class="summary-card">
      <div class="label">${item.label}</div>
      <div class="value">${item.value}</div>
    </div>
  `).join('');

  const coinCards = document.getElementById('coinCards');
  coinCards.innerHTML = dashboardState.coins.map((coin) => {
    const badgeClass = coin.scores.composite > 0.2 ? 'green' : coin.scores.composite < -0.2 ? 'red' : 'neutral';
    const badgeText = coin.ai_summary.stance;
    const changeClass = coin.daily_change_pct >= 0 ? 'positive' : 'negative';
    return `
      <div class="coin-card" data-symbol="${coin.symbol}">
        <div class="symbol-row">
          <strong>${coin.symbol}</strong>
          <span class="badge ${badgeClass}">${badgeText}</span>
        </div>
        <p class="metric-note ${changeClass}">${coin.daily_change_pct.toFixed(2)}%</p>
        <div class="mini-grid">
          <div><small>现价</small><div>${formatNumber(coin.last_price)}</div></div>
          <div><small>情绪</small><div>${coin.kol_sentiment.bias}</div></div>
          <div><small>综合分</small><div>${coin.scores.composite.toFixed(2)}</div></div>
        </div>
      </div>
    `;
  }).join('');

  renderSignals();
  populateSelector();
  renderScoreChart();
  renderAlerts();
}

function renderSignals() {
  const target = document.getElementById('signalsList');
  target.innerHTML = dashboardState.signals.map((signal) => `
    <div class="signal-item">
      <div class="signal-head">
        <strong>${signal.source}</strong>
        <span class="badge ${signal.direction === 'long' ? 'green' : signal.direction === 'short' ? 'red' : 'neutral'}">${signal.direction}</span>
      </div>
      <div>${signal.symbol}</div>
      <p>${signal.note || '无附加说明'}</p>
      <div class="signal-meta">置信度 ${Math.round(signal.confidence * 100)} / 影响力 ${Math.round(signal.influence * 100)} / ${new Date(signal.created_at).toLocaleString('zh-CN')}</div>
    </div>
  `).join('');
}

function populateSelector() {
  const selector = document.getElementById('coinSelector');
  const current = selector.value;
  selector.innerHTML = dashboardState.coins.map((coin) => `<option value="${coin.symbol}">${coin.symbol}</option>`).join('');
  selector.value = dashboardState.coins.some((coin) => coin.symbol === current) ? current : dashboardState.coins[0]?.symbol;
  renderSelectedCoin();
}

function renderSelectedCoin() {
  const symbol = document.getElementById('coinSelector').value;
  const coin = dashboardState.coins.find((item) => item.symbol === symbol);
  if (!coin) return;

  const ai = coin.ai_summary;
  document.getElementById('aiSummary').innerHTML = `
    <h3>${ai.headline}</h3>
    <p><strong>立场：</strong>${ai.stance} / 置信度 ${(ai.confidence * 100).toFixed(0)}%</p>
    <ul>${ai.reasons.map((item) => `<li>${item}</li>`).join('')}</ul>
    <p><strong>风险：</strong></p>
    <ul>${ai.risks.map((item) => `<li>${item}</li>`).join('')}</ul>
  `;

  const supports = coin.technical_levels.supports || [];
  const resistances = coin.technical_levels.resistances || [];
  document.getElementById('levelsTable').innerHTML = `
    <table class="table">
      <thead>
        <tr><th>类型</th><th>价格</th><th>距离</th><th>强度</th></tr>
      </thead>
      <tbody>
        ${supports.map((item) => `<tr><td>支撑</td><td>${item.price}</td><td>${item.distance_pct}%</td><td>${item.strength}</td></tr>`).join('')}
        ${resistances.map((item) => `<tr><td>压力</td><td>${item.price}</td><td>${item.distance_pct}%</td><td>${item.strength}</td></tr>`).join('')}
      </tbody>
    </table>
  `;

  renderPriceChart(coin);
}

function renderScoreChart() {
  const ctx = document.getElementById('scoreChart');
  const labels = dashboardState.coins.map((coin) => coin.symbol);
  const data = dashboardState.coins.map((coin) => coin.scores.composite);
  if (scoreChart) scoreChart.destroy();
  scoreChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: '综合分',
        data,
        backgroundColor: data.map((value) => value >= 0 ? 'rgba(14,203,129,0.7)' : 'rgba(246,70,93,0.7)'),
        borderRadius: 10,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        y: { min: -1, max: 1, grid: { color: 'rgba(255,255,255,0.08)' }, ticks: { color: '#8fa3c7' } },
        x: { ticks: { color: '#edf2ff' }, grid: { display: false } },
      },
    },
  });
}

function renderPriceChart(coin) {
  const ctx = document.getElementById('priceChart');
  const labels = coin.candles.map((_, idx) => idx + 1);
  const prices = coin.candles.map((candle) => candle.close);
  const support = coin.ai_summary.support_price;
  const resistance = coin.ai_summary.resistance_price;
  if (priceChart) priceChart.destroy();
  priceChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: '收盘价',
          data: prices,
          borderColor: '#f3ba2f',
          backgroundColor: 'rgba(243,186,47,0.1)',
          fill: true,
          tension: 0.25,
        },
        {
          label: '支撑',
          data: labels.map(() => support),
          borderColor: 'rgba(14,203,129,0.75)',
          borderDash: [6, 6],
          pointRadius: 0,
        },
        {
          label: '压力',
          data: labels.map(() => resistance),
          borderColor: 'rgba(246,70,93,0.75)',
          borderDash: [6, 6],
          pointRadius: 0,
        },
      ],
    },
    options: {
      plugins: { legend: { labels: { color: '#edf2ff' } } },
      scales: {
        y: { ticks: { color: '#8fa3c7' }, grid: { color: 'rgba(255,255,255,0.08)' } },
        x: { ticks: { color: '#8fa3c7' }, grid: { display: false } },
      },
    },
  });
}

function renderAlerts() {
  document.getElementById('alertList').innerHTML = (dashboardState.alerts || []).map((item) => `
    <div class="alert-item">
      <strong>${item.title}</strong>
      <p>${item.message}</p>
      <div class="signal-meta">${new Date(item.created_at).toLocaleString('zh-CN')} / ${item.status}</div>
    </div>
  `).join('') || '<div class="alert-item">暂无告警日志</div>';
}

document.getElementById('coinSelector').addEventListener('change', renderSelectedCoin);
document.getElementById('refreshBtn').addEventListener('click', () => fetchDashboard(true));
document.getElementById('testAlertBtn').addEventListener('click', async () => {
  await fetch('/api/alerts/test', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: 'Manual Alert', message: '前端触发的测试告警' }),
  });
  await fetchDashboard(true);
});

document.getElementById('coinCards').addEventListener('click', (event) => {
  const card = event.target.closest('[data-symbol]');
  if (!card) return;
  document.getElementById('coinSelector').value = card.dataset.symbol;
  renderSelectedCoin();
});

fetchDashboard().catch((error) => {
  document.body.insertAdjacentHTML('beforeend', `<pre>${error.message}</pre>`);
});
