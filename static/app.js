let priceChart = null;

function showTab(tabId, element) {
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');
  element.classList.add('active');
}

async function analyzeStock() {
  const ticker = document.getElementById('tickerInput').value.trim().toUpperCase();
  if (!ticker) return;

  const btn = document.getElementById('analyzeBtn');
  const loading = document.getElementById('loading');
  btn.disabled = true;
  loading.style.display = 'inline';

  try {
    const scanRes = await fetch('/scan/' + ticker);
    const scanData = await scanRes.json();

    document.getElementById('stockTitle').textContent = ticker + ' Analysis';
    
    const ratingClass = scanData.Rating || 'DATA_INCOMPLETE';
    document.getElementById('ratingContainer').innerHTML = 
      '<span class="rating ' + ratingClass + '">' + ratingClass + '</span>';

    const metrics = [
      { label: 'Current Price', value: scanData.price ? '$' + scanData.price.toFixed(2) : 'N/A', type: 'neutral' },
      { label: 'Intrinsic Value', value: scanData.Intrinsic_Value ? '$' + scanData.Intrinsic_Value.toFixed(2) : 'N/A', type: 'neutral' },
      { label: 'Margin of Safety', value: scanData.Margin_of_Safety ? (scanData.Margin_of_Safety * 100).toFixed(1) + '%' : 'N/A', type: scanData.Margin_of_Safety > 0 ? 'positive' : 'negative' },
      { label: 'ROE', value: scanData.ROE ? (scanData.ROE * 100).toFixed(1) + '%' : 'N/A', type: 'neutral' },
      { label: 'ROIC', value: scanData.ROIC ? (scanData.ROIC * 100).toFixed(1) + '%' : 'N/A', type: 'neutral' },
      { label: 'FCF Yield', value: scanData.FCF_Yield ? (scanData.FCF_Yield * 100).toFixed(2) + '%' : 'N/A', type: 'neutral' },
      { label: 'Debt to Equity', value: scanData.Debt_to_Equity ? scanData.Debt_to_Equity.toFixed(2) : 'N/A', type: 'neutral' }
    ];

    let metricsHtml = '';
    metrics.forEach(m => {
      let valueClass = '';
      if (m.type === 'negative') valueClass = 'negative';
      else if (m.type === 'positive') valueClass = '';
      else valueClass = 'neutral';
      metricsHtml += '<div class="metric"><div class="metric-label">' + m.label + '</div><div class="metric-value ' + valueClass + '">' + m.value + '</div></div>';
    });
    document.getElementById('metricsGrid').innerHTML = metricsHtml;

    const histRes = await fetch('/history/' + ticker + '?period=1y');
    const histData = await histRes.json();

    if (histData.history && histData.history.length > 0) {
      const labels = histData.history.map(h => h.date);
      const prices = histData.history.map(h => h.close);

      if (priceChart) {
        priceChart.destroy();
      }

      document.getElementById('chartArea').innerHTML = '<canvas id="priceChart"></canvas>';
      const ctx = document.getElementById('priceChart').getContext('2d');
      priceChart = new Chart(ctx, {
        type: 'line',
        data: {
          labels: labels,
          datasets: [{
            label: ticker + ' Price',
            data: prices,
            borderColor: '#22c55e',
            backgroundColor: 'transparent',
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.1
          }]
        },
        options: {
          responsive: true,
          plugins: {
            legend: {
              labels: { color: '#e5e7eb' }
            }
          },
          scales: {
            x: {
              ticks: { color: '#9ca3af', maxTicksLimit: 12 },
              grid: { color: '#1f2937' }
            },
            y: {
              ticks: { color: '#9ca3af' },
              grid: { color: '#1f2937' }
            }
          }
        }
      });
    } else {
      document.getElementById('chartArea').innerHTML = '<div class="no-data">No chart data available.</div>';
    }

    document.getElementById('results').style.display = 'block';

  } catch (error) {
    alert('Error analyzing stock: ' + error.message);
  } finally {
    btn.disabled = false;
    loading.style.display = 'none';
  }
}

document.addEventListener('DOMContentLoaded', function() {
  const tickerInput = document.getElementById('tickerInput');
  if (tickerInput) {
    tickerInput.addEventListener('keypress', function(event) {
      if (event.key === 'Enter') {
        analyzeStock();
      }
    });
  }
});
