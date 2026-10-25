"""
Stocks tool
-----------
If the client company is public, grab basic market facts with yfinance.
Private companies simply return an empty list (that is normal, not an error).
"""
import logging

from email_agent.schemas import ClientProfile, ResearchItem

log = logging.getLogger(__name__)


def _find_ticker(company_name: str) -> str:
    """Search Yahoo Finance for a stock symbol matching the company name."""
    try:
        import yfinance as yf

        for quote in yf.Search(company_name, max_results=5).quotes:
            if quote.get("quoteType") == "EQUITY":
                return quote.get("symbol", "")
    except Exception as err:
        log.info("Ticker lookup failed: %s", err)
    return ""


def research_stocks(client: ClientProfile) -> list[ResearchItem]:
    try:
        import yfinance as yf

        ticker = client.stock_ticker or _find_ticker(client.company_name)
        if not ticker:
            return []
        stock = yf.Ticker(ticker)
        info = stock.info or {}
        # Make sure the match is really this company (avoid wrong tickers)
        name = (info.get("longName") or info.get("shortName") or "").lower()
        if client.company_name.split()[0].lower() not in name:
            return []

        hist = stock.history(period="6mo")
        change = ""
        if len(hist) > 1:
            pct = (hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100
            change = f"6-month price change: {pct:+.1f}%. "

        facts = (
            f"Ticker: {ticker}. Exchange: {info.get('exchange')}. Sector: {info.get('sector')}. "
            f"Market cap: {info.get('marketCap')}. Revenue: {info.get('totalRevenue')}. "
            f"Employees: {info.get('fullTimeEmployees')}. {change}"
        )
        return [ResearchItem(source="stocks", title=f"{name.title()} ({ticker})", content=facts)]
    except Exception as err:
        log.info("Stock research skipped: %s", err)
        return []
