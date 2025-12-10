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
        return inc.loc["Net Income"].iloc[0] / bs.loc["Total Stockholder Equity"].iloc[0]
    except:
        return None

def calculate_roic(ticker):
    try:
        stock = yf.Ticker(ticker)
        inc = stock.financials
        bs = stock.balance_sheet
        ebit = inc.loc["Ebit"].iloc[0]
        invested_capital = bs.loc["Total Assets"].iloc[0] - bs.loc["Total Current Liabilities"].iloc[0]
        return ebit / invested_capital
    except:
        return None

def calculate_fcf_yield(ticker):
    try:
        stock = yf.Ticker(ticker)
        cf = stock.cashflow
        fcf = cf.loc["Total Cash From Operating Activities"].iloc[0] - abs(cf.loc["Capital Expenditures"].iloc[0])
        price = stock.history(period="1d")["Close"].iloc[-1]
        shares = stock.info["sharesOutstanding"]
        market_cap = price * shares
        return fcf / market_cap
    except:
        return None

def calculate_de_ratio(ticker):
    try:
        stock = yf.Ticker(ticker)
        bs = stock.balance_sheet
        return bs.loc["Long Term Debt"].iloc[0] / bs.loc["Total Stockholder Equity"].iloc[0]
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
