from fastapi import FastAPI
import yfinance as yf

app = FastAPI()

@app.get("/")
def home():
    return {
        "message": "Investment Scanner API",
        "usage": "GET /scan/{ticker} - Returns ROE, ROIC, FCF Yield, and Debt-to-Equity for a stock",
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

@app.get("/scan/{ticker}")
def scan_ticker(ticker: str):
    return {
        "ticker": ticker.upper(),
        "ROE": calculate_roe(ticker),
        "ROIC": calculate_roic(ticker),
        "FCF_Yield": calculate_fcf_yield(ticker),
        "Debt_to_Equity": calculate_de_ratio(ticker)
    }
