from fastapi import FastAPI
import yfinance as yf

app = FastAPI()

@app.get("/")
def home():
    return {
        "message": "Investment Scanner API",
        "usage": "GET /scan/{ticker} - Returns Buffett-style analysis for a stock",
        "example": "/scan/AAPL"
    }

def calculate_roe(ticker):
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        bs = stock.balance_sheet
        net_income = inc.loc["Net Income"].iloc[0]
        equity = bs.loc["Stockholders Equity"].iloc[0]
        return float(net_income / equity)
    except:
        return None

def calculate_roic(ticker):
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        bs = stock.balance_sheet
        ebit = inc.loc["EBIT"].iloc[0]
        total_assets = bs.loc["Total Assets"].iloc[0]
        current_liabilities = bs.loc["Current Liabilities"].iloc[0]
        invested_capital = total_assets - current_liabilities
        return float(ebit / invested_capital)
    except:
        return None

def calculate_fcf_yield(ticker):
    try:
        stock = yf.Ticker(ticker)
        cf = stock.cashflow
        operating_cf = cf.loc["Operating Cash Flow"].iloc[0]
        capex = cf.loc["Capital Expenditure"].iloc[0]
        fcf = operating_cf + capex
        price = stock.history(period="1d")["Close"].iloc[-1]
        shares = stock.info.get("sharesOutstanding", 0)
        if shares == 0:
            return None
        market_cap = price * shares
        return float(fcf / market_cap)
    except:
        return None

def calculate_de_ratio(ticker):
    try:
        stock = yf.Ticker(ticker)
        bs = stock.balance_sheet
        long_term_debt = bs.loc["Long Term Debt"].iloc[0]
        equity = bs.loc["Stockholders Equity"].iloc[0]
        return float(long_term_debt / equity)
    except:
        return None

def calculate_intrinsic_value(ticker):
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        cf = stock.cashflow

        net_income = inc.loc["Net Income"].iloc[0]
        depreciation = cf.loc["Depreciation And Amortization"].iloc[0]
        capex = abs(cf.loc["Capital Expenditure"].iloc[0])
        owner_earnings = net_income + depreciation - capex

        shares = stock.info.get("sharesOutstanding", 0)
        if shares == 0:
            return None

        growth_rate = 0.05
        discount_rate = 0.09

        intrinsic_value = owner_earnings * (1 + growth_rate) / (discount_rate - growth_rate)
        intrinsic_per_share = intrinsic_value / shares

        return float(intrinsic_per_share)
    except:
        return None

@app.get("/scan/{ticker}")
def scan_ticker(ticker: str):
    roe = calculate_roe(ticker)
    roic = calculate_roic(ticker)
    fcf_yield = calculate_fcf_yield(ticker)
    debt_equity = calculate_de_ratio(ticker)
    intrinsic_value = calculate_intrinsic_value(ticker)

    stock = yf.Ticker(ticker)
    try:
        price = float(stock.history(period="1d")["Close"].iloc[-1])
    except:
        price = None

    if intrinsic_value and price:
        margin_of_safety = float((intrinsic_value - price) / intrinsic_value)
    else:
        margin_of_safety = None

    if intrinsic_value and price and price < intrinsic_value * 0.7:
        rating = "BUY"
    elif intrinsic_value and price and price < intrinsic_value:
        rating = "HOLD"
    else:
        rating = "AVOID"

    return {
        "ticker": ticker.upper(),
        "price": price,
        "ROE": roe,
        "ROIC": roic,
        "FCF_Yield": fcf_yield,
        "Debt_to_Equity": debt_equity,
        "Intrinsic_Value": intrinsic_value,
        "Margin_of_Safety": margin_of_safety,
        "Rating": rating
    }
