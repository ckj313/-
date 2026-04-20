const defaultSymbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'DOGEUSDT'];
const symbolSelect = document.getElementById('symbolSelect');
const refreshBtn = document.getElementById('refreshBtn');
const summaryText = document.getElementById('summaryText');
const lastPrice = document.getElementById('lastPrice');
const changePercent = document.getElementById('changePercent');
const heatScore = document.getElementById('heatScore');
const supportList = document.getElementById('supportList');
const resistanceList = document.getElementById('resistanceList');
const kolList = document.getElementById('kolList');
const alertList = document.getElementById('alertList');
const overviewGrid = document.getElementById('overviewGrid');
const sentimentMeta = document.getElementById('sentimentMeta');
const form = document.getElementById('signalForm');
const priceChart = echarts.init(document.getElementById('priceChart'));

function populateSymbols(symbols = defaultSymbols) {
  symbolSelect.innerHTML = symbols
    .map((symbol) => `<option value="${symbol}">${symbol}</option>`)
    .join('');
}

function renderLevels(target, levels, emptyText) {
  if (!levels.length) {
    target.innerHTML = `<li>${emptyText}</li>`;
    return;
  }
  target.innerHTML = levels
    .map((level) => `<li><strong>${level.price.toFixed(2)}</strong><span>强度 ${level.strength.toFixed(2)} · 触点 ${level.touches}</span></li>`)
    .join('');
}

function renderOverview(rows) {
  overviewGrid.innerHTML = rows
    .map(
      (row) => `
        <article class="overview-item ${row.change_percent >= 0 ? 'up' : 'down'}" data-symbol="${row.symbol}">
          <div>
            <h3>${row.symbol}</h3>
            <p>${row.summary}</p>
          </div>
          <div class="overview-metrics">
            <strong>${row.last_price.toFixed(2)}</strong>
            <span>${row.change_percent.toFixed(2)}%</span>
            <em>热度 ${row.market_heat_score.toFixed(1)}</em>
          </div>
        </article>
      `,
    )
    .join('');
  document.querySelectorAll('.overview-item').forEach((node) => {
    node.addEventListener('click', () => {
      symbolSelect.value = node.dataset.symbol;
      loadDashboard(node.dataset.symbol);
    });
  });
}

function renderChart(candles, levels) {
  const categoryData = candles.map((item) => new Date(item.open_time).toLocaleString());
  const values = candles.map((item) => [item.open, item.close, item.low, item.high]);
  const markLines = [
    ...(levels.supports || []).map((item) => ({ yAxis: item.price, lineStyle: { color: '#18a058' } })),
    ...(levels.resistances || []).map((item) => ({ yAxis: item.price, lineStyle: { color: '#d03050' } })),
  ];
  priceChart.setOption({
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: categoryData, scale: true, boundaryGap: false },
    yAxis: { scale: true },
    series: [
      {
        type: 'candlestick',
        data: values,
        itemStyle: {
          color: '#18a058',
          color0: '#d03050',
          borderColor: '#18a058',
          borderColor0: '#d03050',
        },
        markLine: { symbol: 'none', data: markLines },
      },
    ],
  });
}

async function loadOverview() {
  const response = await fetch('/api/overview');
  const rows = await response.json();
  populateSymbols(rows.map((row) => row.symbol));
  renderOverview(rows);
}

async function loadDashboard(symbol) {
  const response = await fetch(`/api/dashboard/${symbol}`);
  const payload = await response.json();
  summaryText.textContent = payload.summary;
  lastPrice.textContent = payload.last_price.toFixed(2);
  changePercent.textContent = `${payload.change_percent.toFixed(2)}%`;
  heatScore.textContent = payload.market_heat_score.toFixed(1);
  renderLevels(supportList, payload.levels.supports || [], '暂无支撑');
  renderLevels(resistanceList, payload.levels.resistances || [], '暂无压力');
  sentimentMeta.innerHTML = `
    <span class="pill ${payload.sentiment.bias}">${payload.sentiment.bias}</span>
    <span>多头 ${payload.sentiment.long_score.toFixed(1)}</span>
    <span>空头 ${payload.sentiment.short_score.toFixed(1)}</span>
    <span>情绪分 ${payload.sentiment.composite_score.toFixed(1)}</span>
  `;
  kolList.innerHTML = (payload.sentiment.top_signals || [])
    .map(
      (signal) => `
        <li>
          <div>
            <strong>${signal.kol_name}</strong>
            <span>${signal.source} · ${signal.side}</span>
          </div>
          <p>${signal.text}</p>
        </li>
      `,
    )
    .join('');
  alertList.innerHTML = (payload.alerts || [])
    .map((alert) => `<li class="${alert.severity}">${alert.category} · ${alert.message}</li>`)
    .join('') || '<li>当前无额外告警</li>';
  renderChart(payload.candles || [], payload.levels || {});
}

refreshBtn.addEventListener('click', async () => {
  await fetch(`/api/refresh?symbol=${symbolSelect.value}`, { method: 'POST' });
  await loadOverview();
  await loadDashboard(symbolSelect.value);
});

symbolSelect.addEventListener('change', () => loadDashboard(symbolSelect.value));

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(form);
  const payload = Object.fromEntries(formData.entries());
  payload.confidence = Number(payload.confidence);
  payload.influence = Number(payload.influence);
  payload.symbol = String(payload.symbol).toUpperCase();
  const response = await fetch('/api/kol/signals', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (response.ok) {
    form.reset();
    await loadDashboard(symbolSelect.value);
  }
});

window.addEventListener('resize', () => priceChart.resize());

(async function init() {
  populateSymbols();
  await loadOverview();
  await loadDashboard(symbolSelect.value || defaultSymbols[0]);
})();
