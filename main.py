from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import yfinance as yf
from typing import List, Optional

app = FastAPI(
    title="Buffett Investment Engine",
    description="Scan stocks, screen sectors, and build simple portfolios using Warren Buffett-style metrics.",
    version="1.0"
)

def calculate_roe(ticker: str) -> Optional[float]:
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        bs = stock.balance_sheet

        net_income = inc.loc["Net Income"].iloc[0]
        equity_row_candidates = [
            "Stockholders Equity",
            "Total Stockholder Equity",
            "Total Stockholders Equity",
            "Total Stockholders' Equity",
        ]
        equity = None
        for row in equity_row_candidates:
            if row in bs.index:
                equity = bs.loc[row].iloc[0]
                break

        if equity is None or equity == 0:
            return None

        return float(net_income / equity)
    except Exception:
        return None


def calculate_roic(ticker: str) -> Optional[float]:
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        bs = stock.balance_sheet

        ebit_row_candidates = ["EBIT", "Ebit"]
        ebit = None
        for row in ebit_row_candidates:
            if row in inc.index:
                ebit = inc.loc[row].iloc[0]
                break

        if ebit is None:
            return None

        total_assets = bs.loc["Total Assets"].iloc[0]
        current_liab_candidates = ["Current Liabilities", "Total Current Liabilities"]
        current_liab = None
        for row in current_liab_candidates:
            if row in bs.index:
                current_liab = bs.loc[row].iloc[0]
                break

        if current_liab is None:
            return None

        invested_capital = total_assets - current_liab

        if invested_capital == 0:
            return None

        return float(ebit / invested_capital)
    except Exception:
        return None


def calculate_fcf_yield(ticker: str) -> Optional[float]:
    try:
        stock = yf.Ticker(ticker)
        cf = stock.cashflow

        cfo_candidates = ["Operating Cash Flow", "Total Cash From Operating Activities"]
        cfo = None
        for row in cfo_candidates:
            if row in cf.index:
                cfo = cf.loc[row].iloc[0]
                break

        capex_candidates = ["Capital Expenditure", "Capital Expenditures"]
        capex = None
        for row in capex_candidates:
            if row in cf.index:
                capex = abs(cf.loc[row].iloc[0])
                break

        if cfo is None or capex is None:
            return None

        fcf = cfo - capex

        hist = stock.history(period="1d")
        price = hist["Close"].iloc[-1]
        shares = stock.info.get("sharesOutstanding", None)

        if not shares:
            return None

        market_cap = price * shares
        if market_cap == 0:
            return None

        return float(fcf / market_cap)
    except Exception:
        return None


def calculate_de_ratio(ticker: str) -> Optional[float]:
    try:
        stock = yf.Ticker(ticker)
        bs = stock.balance_sheet

        long_term_debt_row_candidates = [
            "Long Term Debt",
            "Long Term Debt Noncurrent",
            "Long Term Debt And Capital Lease Obligation"
        ]
        debt = None
        for row in long_term_debt_row_candidates:
            if row in bs.index:
                debt = bs.loc[row].iloc[0]
                break

        if debt is None:
            return None

        equity_row_candidates = [
            "Stockholders Equity",
            "Total Stockholder Equity",
            "Total Stockholders Equity",
            "Total Stockholders' Equity",
        ]
        equity = None
        for row in equity_row_candidates:
            if row in bs.index:
                equity = bs.loc[row].iloc[0]
                break

        if equity is None or equity == 0:
            return None

        return float(debt / equity)
    except Exception:
        return None


def calculate_intrinsic_value_per_share(ticker: str) -> Optional[float]:
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        cf = stock.cashflow

        net_income = inc.loc["Net Income"].iloc[0]
        dep_row_candidates = ["Depreciation And Amortization", "Depreciation", "Depreciation & amortization"]
        depreciation = 0
        for row in dep_row_candidates:
            if row in cf.index:
                depreciation = cf.loc[row].iloc[0]
                break

        capex_candidates = ["Capital Expenditure", "Capital Expenditures"]
        capex = 0
        for row in capex_candidates:
            if row in cf.index:
                capex = abs(cf.loc[row].iloc[0])
                break

        owner_earnings = net_income + depreciation - capex

        shares = stock.info.get("sharesOutstanding", None)
        if not shares or owner_earnings <= 0:
            return None

        growth_rate = 0.05
        discount_rate = 0.09

        if discount_rate <= growth_rate:
            return None

        intrinsic_total = owner_earnings * (1 + growth_rate) / (discount_rate - growth_rate)
        intrinsic_per_share = intrinsic_total / shares
        return float(intrinsic_per_share)
    except Exception:
        return None


def analyze_ticker(ticker: str) -> dict:
    ticker = ticker.upper()
    stock = yf.Ticker(ticker)
    hist = stock.history(period="1d")
    if hist.empty:
        current_price = None
    else:
        current_price = float(hist["Close"].iloc[-1])

    roe = calculate_roe(ticker)
    roic = calculate_roic(ticker)
    fcf_yield = calculate_fcf_yield(ticker)
    de_ratio = calculate_de_ratio(ticker)
    intrinsic = calculate_intrinsic_value_per_share(ticker)

    if intrinsic and current_price:
        margin_of_safety = (intrinsic - current_price) / intrinsic
    else:
        margin_of_safety = None

    if intrinsic is None or current_price is None:
        rating = "DATA_INCOMPLETE"
    elif current_price < intrinsic * 0.7:
        rating = "BUY"
    elif current_price < intrinsic:
        rating = "HOLD"
    else:
        rating = "AVOID"

    return {
        "ticker": ticker,
        "price": current_price,
        "ROE": roe,
        "ROIC": roic,
        "FCF_Yield": fcf_yield,
        "Debt_to_Equity": de_ratio,
        "Intrinsic_Value": intrinsic,
        "Margin_of_Safety": margin_of_safety,
        "Rating": rating,
    }


SECTOR_TICKERS = {
    "tech": ["AAPL", "MSFT", "NVDA", "GOOGL", "META", "ADBE", "ORCL", "AMD", "CRM", "AVGO"],
    "energy": ["XOM", "CVX", "COP", "EOG", "SLB", "MPC", "PSX"],
    "finance": ["JPM", "BAC", "WFC", "GS", "MS", "BLK", "SCHW"],
    "consumer": ["PG", "KO", "PEP", "MCD", "COST", "WMT", "DIS"],
}


class PortfolioRequest(BaseModel):
    capital: float
    tickers: List[str]


@app.get("/", response_class=HTMLResponse)
def dashboard_home():
    return """
    <html>
      <head>
        <title>Buffett Investment Engine</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
          * { box-sizing: border-box; }
          body { font-family: Arial, sans-serif; margin: 0; padding: 40px; background: #0b1120; color: #e5e7eb; }
          h1 { color: #38bdf8; margin-bottom: 30px; }
          .tabs { display: flex; gap: 10px; margin-bottom: 20px; }
          .tab { padding: 12px 24px; background: #1f2937; border: none; color: #e5e7eb; cursor: pointer; border-radius: 8px; font-size: 16px; }
          .tab:hover { background: #374151; }
          .tab.active { background: #22c55e; color: #000; }
          .tab-content { display: none; }
          .tab-content.active { display: block; }
          .card { background: #020617; padding: 20px; border-radius: 12px; margin-bottom: 20px; border: 1px solid #1f2937; }
          input[type="text"] { padding: 12px; font-size: 16px; border-radius: 8px; border: 1px solid #374151; background: #111827; color: #e5e7eb; width: 200px; }
          button { padding: 12px 24px; font-size: 16px; background: #22c55e; color: #000; border: none; border-radius: 8px; cursor: pointer; margin-left: 10px; }
          button:hover { background: #16a34a; }
          button:disabled { background: #374151; color: #9ca3af; cursor: not-allowed; }
          .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-top: 20px; }
          .metric { background: #111827; padding: 15px; border-radius: 8px; }
          .metric-label { color: #9ca3af; font-size: 14px; }
          .metric-value { color: #22c55e; font-size: 24px; font-weight: bold; margin-top: 5px; }
          .metric-value.negative { color: #ef4444; }
          .metric-value.neutral { color: #eab308; }
          .rating { font-size: 28px; padding: 10px 20px; border-radius: 8px; display: inline-block; margin-top: 15px; }
          .rating.BUY { background: #22c55e; color: #000; }
          .rating.HOLD { background: #eab308; color: #000; }
          .rating.AVOID { background: #ef4444; color: #fff; }
          .rating.DATA_INCOMPLETE { background: #6b7280; color: #fff; }
          .chart-container { margin-top: 30px; background: #020617; padding: 20px; border-radius: 12px; border: 1px solid #1f2937; }
          .no-data { color: #9ca3af; text-align: center; padding: 40px; }
          a { color: #22c55e; }
          code { background: #111827; padding: 2px 6px; border-radius: 4px; }
          #loading { display: none; color: #38bdf8; margin-left: 10px; }
        </style>
      </head>
      <body>
        <h1>Buffett Investment Engine</h1>
        
        <div class="tabs">
          <button class="tab active" onclick="showTab('scanner')">Stock Scanner</button>
          <button class="tab" onclick="showTab('api')">API Reference</button>
        </div>

        <div id="scanner" class="tab-content active">
          <div class="card">
            <h2>Analyze a Stock</h2>
            <input type="text" id="tickerInput" placeholder="Enter ticker (e.g., AAPL)" onkeypress="if(event.key==='Enter') analyzeStock()">
            <button onclick="analyzeStock()" id="analyzeBtn">Analyze</button>
            <span id="loading">Loading...</span>
          </div>

          <div id="results" style="display: none;">
            <div class="card">
              <h2 id="stockTitle">AAPL Analysis</h2>
              <div id="ratingContainer"></div>
              <div class="metrics-grid" id="metricsGrid"></div>
            </div>

            <div class="chart-container">
              <h3>Price History (1 Year)</h3>
              <div id="chartArea">
                <canvas id="priceChart"></canvas>
              </div>
            </div>
          </div>
        </div>

        <div id="api" class="tab-content">
          <div class="card">
            <h2>1. Scan a single stock</h2>
            <p>Use the <code>GET /scan/{ticker}</code> endpoint.</p>
            <p>Example: <code>/scan/AAPL</code> or <code>/scan/MSFT</code></p>
          </div>
          <div class="card">
            <h2>2. Screen a sector</h2>
            <p>Use the <code>GET /sector/{sector_name}</code> endpoint.</p>
            <p>Available sectors: <code>tech</code>, <code>energy</code>, <code>finance</code>, <code>consumer</code></p>
          </div>
          <div class="card">
            <h2>3. Price history</h2>
            <p>Use the <code>GET /history/{ticker}?period=1y</code> endpoint.</p>
            <p>Periods: <code>1mo</code>, <code>3mo</code>, <code>6mo</code>, <code>1y</code>, <code>5y</code>, <code>max</code></p>
          </div>
          <div class="card">
            <h2>4. Build a portfolio</h2>
            <p>Use the <code>POST /portfolio</code> endpoint with JSON body.</p>
          </div>
          <div class="card">
            <h2>5. Interactive API docs</h2>
            <p>Go to <a href="/docs">/docs</a> to explore and test all endpoints.</p>
          </div>
        </div>

        <script>
          let priceChart = null;

          function showTab(tabId) {
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.getElementById(tabId).classList.add('active');
            event.target.classList.add('active');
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
                document.getElementById('chartArea').innerHTML = '<canvas id="priceChart"></canvas>';
                const newCtx = document.getElementById('priceChart').getContext('2d');
                priceChart = new Chart(newCtx, {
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
        </script>
      </body>
    </html>
    """


@app.get("/scan/{ticker}")
def scan_ticker(ticker: str):
    return analyze_ticker(ticker)


@app.get("/history/{ticker}")
def price_history(ticker: str, period: str = "1y"):
    ticker = ticker.upper()
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)

    if hist.empty:
        return {"ticker": ticker, "period": period, "history": []}

    history = []
    for idx, row in hist.iterrows():
        history.append({
            "date": idx.strftime("%Y-%m-%d"),
            "close": float(row["Close"])
        })

    return {
        "ticker": ticker,
        "period": period,
        "history": history
    }


@app.get("/sector/{sector_name}")
def scan_sector(sector_name: str):
    key = sector_name.lower()
    if key not in SECTOR_TICKERS:
        return {
            "sector": sector_name,
            "available_sectors": list(SECTOR_TICKERS.keys()),
            "error": "Unknown sector. Use one of the available_sectors."
        }

    tickers = SECTOR_TICKERS[key]
    results = [analyze_ticker(t) for t in tickers]

    results_sorted = sorted(
        results,
        key=lambda x: (x.get("Margin_of_Safety") is not None, x.get("Margin_of_Safety") or -999),
        reverse=True
    )

    top5 = results_sorted[:5]

    return {
        "sector": key,
        "tickers": tickers,
        "top_5_by_margin_of_safety": top5,
        "all_results": results_sorted
    }


@app.post("/portfolio")
def build_portfolio(req: PortfolioRequest):
    analyses = [analyze_ticker(t) for t in req.tickers]

    scores = []
    for a in analyses:
        mos = a.get("Margin_of_Safety")
        if mos is None or mos <= 0:
            scores.append(0.0)
        else:
            scores.append(float(mos))

    total_score = sum(scores)
    if total_score == 0:
        per_stock = req.capital / max(len(analyses), 1)
        allocations = []
        for a in analyses:
            price = a.get("price") or 0
            shares = int(per_stock / price) if price else 0
            allocations.append({
                "ticker": a["ticker"],
                "rating": a["Rating"],
                "price": price,
                "allocated_cash": round(per_stock, 2),
                "shares": shares
            })
        return {
            "strategy": "equal_weight (no positive margin_of_safety found)",
            "total_capital": req.capital,
            "allocations": allocations
        }

    allocations = []
    for a, score in zip(analyses, scores):
        weight = score / total_score if total_score > 0 else 0
        cash_for_this = req.capital * weight
        price = a.get("price") or 0
        shares = int(cash_for_this / price) if price else 0
        allocations.append({
            "ticker": a["ticker"],
            "rating": a["Rating"],
            "price": price,
            "weight": round(weight, 3),
            "allocated_cash": round(cash_for_this, 2),
            "shares": shares
        })

    return {
        "strategy": "margin_of_safety_weighted",
        "total_capital": req.capital,
        "allocations": allocations
    }
