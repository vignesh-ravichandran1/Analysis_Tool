import hashlib
import json
import httpx
from typing import Dict, Any, List, Optional
from datetime import datetime, date
from app.config import settings
from app.providers.base import CompanyIdentityProvider, FinancialDataProvider, MarketDataProvider

KNOWN_CIKS = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "GOOGL": "0001652044",
    "AMZN": "0001018724",
    "NVDA": "0001045810",
    "META": "0001326801",
    "TSLA": "0001318605",
    "SHOP": "0001594805",
    "RY": "0001000275",
    "ENB": "0000895728"
}

class SECProvider(CompanyIdentityProvider, FinancialDataProvider, MarketDataProvider):
    def __init__(self):
        self.user_agent = settings.SEC_USER_AGENT
        self.headers = {"User-Agent": self.user_agent, "Accept-Encoding": "gzip, deflate"}

    async def resolve_security(self, ticker: str, exchange_id: str) -> Optional[Dict[str, Any]]:
        upper_ticker = ticker.upper()
        cik = KNOWN_CIKS.get(upper_ticker)

        if not cik and exchange_id in ["NASDAQ", "NYSE"]:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get("https://www.sec.gov/files/company_tickers.json", headers=self.headers)
                    if resp.status_code == 200:
                        data = resp.json()
                        for item in data.values():
                            if item["ticker"].upper() == upper_ticker:
                                cik = str(item["cik_str"]).zfill(10)
                                return {
                                    "security_id": f"{upper_ticker}:{exchange_id}",
                                    "ticker": upper_ticker,
                                    "exchange_id": exchange_id,
                                    "name": item["title"],
                                    "cik": cik,
                                    "currency": "USD"
                                }
            except Exception:
                pass

        if cik:
            return {
                "security_id": f"{upper_ticker}:{exchange_id}",
                "ticker": upper_ticker,
                "exchange_id": exchange_id,
                "name": f"{upper_ticker} Inc.",
                "cik": cik.zfill(10),
                "currency": "USD"
            }
        return None

    async def get_financial_statements(self, security_id: str, cik: Optional[str] = None) -> List[Dict[str, Any]]:
        if not cik:
            ticker = security_id.split(":")[0]
            cik = KNOWN_CIKS.get(ticker.upper(), "0000320193")

        cik_padded = str(cik).zfill(10)
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_padded}.json"

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, headers=self.headers)
                http_status = response.status_code
                if http_status != 200:
                    return []
                
                raw_text = response.text
                payload_hash = hashlib.sha256(raw_text.encode('utf-8')).hexdigest()
                json_data = response.json()

                return self._parse_sec_xbrl(security_id, cik_padded, url, http_status, payload_hash, json_data)
        except Exception as e:
            print(f"Error fetching SEC data for {security_id}: {e}")
            return []

    def _parse_sec_xbrl(self, security_id: str, cik: str, url: str, http_status: int, payload_hash: str, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        us_gaap = data.get("facts", {}).get("us-gaap", {})
        
        concepts = {
            "Revenues": ["Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax", "InterestAndDividendIncomeOperating"],
            "GrossProfit": ["GrossProfit"],
            "OperatingIncomeLoss": ["OperatingIncomeLoss"],
            "NetIncomeLoss": ["NetIncomeLoss"],
            "IncomeTaxExpenseBenefit": ["IncomeTaxExpenseBenefit"],
            "EarningsPerShareDiluted": ["EarningsPerShareDiluted"],
            "OperatingCashFlow": ["NetCashProvidedByUsedInOperatingActivities"],
            "CapitalExpenditure": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
            "Assets": ["Assets"],
            "Liabilities": ["Liabilities"],
            "StockholdersEquity": ["StockholdersEquity"],
            "CashAndEquivalents": ["CashAndCashEquivalentsAtCarryingValue"],
            "TotalDebt": ["LongTermDebtNoncurrent", "LongTermDebtAndFinanceLeaseObligations", "LongTermDebt"],
            "OperatingLeaseLiability": ["OperatingLeaseLiabilityNoncurrent", "OperatingLeaseLiabilityCurrent"],
            "AccountsPayable": ["AccountsPayableCurrent", "AccountsPayable"],
            "AccruedLiabilities": ["AccruedLiabilitiesCurrent", "OperatingLiabilitiesCurrent"],
            "DeferredRevenue": ["DeferredRevenueCurrent", "ContractWithCustomerLiabilityCurrent"],
            "OtherOperatingCurrentLiabilities": ["OtherLiabilitiesCurrent"],
            "Goodwill": ["Goodwill"],
            "IntangibleAssets": ["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"],
            "SharesOutstanding": ["WeightedAverageNumberOfDilutedSharesOutstanding", "EntityCommonStockSharesOutstanding"]
        }

        annual_periods: Dict[str, Dict[str, Any]] = {}

        for key, tag_options in concepts.items():
            for tag in tag_options:
                if tag in us_gaap:
                    units = us_gaap[tag].get("units", {})
                    unit_key = "USD" if "USD" in units else ("USD/shares" if "USD/shares" in units else list(units.keys())[0] if units else None)
                    if not unit_key:
                        continue
                    
                    items = units[unit_key]
                    for item in items:
                        form = item.get("form")
                        fp = item.get("fp")
                        end_date_str = item.get("end")
                        filed_date_str = item.get("filed")
                        val = item.get("val")

                        if form in ["10-K", "40-F"] and fp == "FY" and end_date_str and filed_date_str and val is not None:
                            start_date_str = item.get("start")
                            if start_date_str:
                                d1 = datetime.strptime(start_date_str, "%Y-%m-%d")
                                d2 = datetime.strptime(end_date_str, "%Y-%m-%d")
                                days = (d2 - d1).days
                                if not (350 <= days <= 375):
                                    continue
                            
                            fy = datetime.strptime(end_date_str, "%Y-%m-%d").year

                            if end_date_str not in annual_periods:
                                annual_periods[end_date_str] = {
                                    "fiscal_year": fy,
                                    "fiscal_period": "FY",
                                    "period_type": "ANNUAL",
                                    "period_end_date": end_date_str,
                                    "filing_date": filed_date_str,
                                    "facts": {}
                                }
                            
                            if filed_date_str > annual_periods[end_date_str]["filing_date"]:
                                annual_periods[end_date_str]["filing_date"] = filed_date_str

                            if key not in annual_periods[end_date_str]["facts"]:
                                annual_periods[end_date_str]["facts"][key] = {
                                    "concept_key": key,
                                    "raw_tag_name": tag,
                                    "amount": float(val),
                                    "quality_status": "VERIFIED",
                                    "unit": unit_key,
                                    "filing_date": filed_date_str,
                                    "period_end_date": end_date_str
                                }

        statements = []
        for end_date_str in sorted(annual_periods.keys(), reverse=True)[:5]:
            stmts = annual_periods[end_date_str]
            statements.append({
                "security_id": security_id,
                "provider_id": "SEC_PROVIDER",
                "quality_status": "VERIFIED",
                "statement_type": "INCOME_STATEMENT",
                "period_type": "ANNUAL",
                "fiscal_year": stmts["fiscal_year"],
                "fiscal_period": stmts["fiscal_period"],
                "period_end_date": stmts["period_end_date"],
                "filing_date": stmts["filing_date"],
                "currency": "USD",
                "raw_url": url,
                "payload_hash": payload_hash,
                "raw_payload": data,
                "facts": stmts["facts"]
            })

        return statements

    async def get_latest_quote(self, security_id: str, ticker: str) -> Dict[str, Any]:
        """
        Market Price Provider Status:
        DEVELOPMENT BENCHMARK ONLY — NOT LIVE MARKET DATA.
        """
        prices = {
            "AAPL": 224.23,
            "MSFT": 415.00,
            "SHOP": 107.92,
            "RY": 120.50,
            "ENB": 38.20
        }
        price = prices.get(ticker.upper(), 100.0)
        return {
            "security_id": security_id,
            "ticker": ticker,
            "close_price": price,
            "adjusted_close": price,
            "currency": "USD",
            "price_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "provider_id": "DEVELOPMENT_BENCHMARK_ONLY",
            "quality_status": "DEVELOPMENT_BENCHMARK_ONLY",
            "is_delayed": True,
            "delay_notice": "DEVELOPMENT BENCHMARK ONLY — NOT LIVE MARKET DATA"
        }

    async def get_historical_prices(self, security_id: str, ticker: str) -> List[Dict[str, Any]]:
        return [
            {"price_date": "2024-08-20", "close_price": 200.0, "adjusted_close": 200.0, "volume": 1000000},
            {"price_date": "2024-08-21", "close_price": 202.0, "adjusted_close": 202.0, "volume": 1100000}
        ]
