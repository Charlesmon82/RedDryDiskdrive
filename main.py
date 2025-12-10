from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import yfinance as yf
from typing import List, Optional
import math

app = FastAPI(
    title="Buffett Investment Engine",
    description="Scan stocks, screen sectors, and build simple portfolios using Warren Buffett-style metrics.",
    version="1.0"
)

app.mount("/static", StaticFiles(directory="static"), name="static")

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


@app.get("/")
def dashboard_home():
    return FileResponse("templates/index.html", media_type="text/html")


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
        close_val = row["Close"]
        if math.isnan(close_val) or math.isinf(close_val):
            continue
        history.append({
            "date": idx.strftime("%Y-%m-%d"),
            "close": float(close_val)
        })

    return {
        "ticker": ticker,
        "period": period,
        "history": history
    }


@app.get("/sector/{sector_name}")
def scan_sector(sector_name: str):
    key = sector_name.lower()
    
    if key == "all":
        all_tickers = []
        for sector_tickers in SECTOR_TICKERS.values():
            all_tickers.extend(sector_tickers)
        tickers = list(set(all_tickers))
    elif key not in SECTOR_TICKERS:
        return {
            "sector": sector_name,
            "available_sectors": list(SECTOR_TICKERS.keys()) + ["all"],
            "error": "Unknown sector. Use one of the available_sectors."
        }
    else:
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
