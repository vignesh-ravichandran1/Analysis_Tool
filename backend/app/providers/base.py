from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import date

class CompanyIdentityProvider(ABC):
    @abstractmethod
    async def resolve_security(self, ticker: str, exchange_id: str) -> Optional[Dict[str, Any]]:
        """Resolves ticker + exchange into CIK, official name, currency, and FIGI."""
        pass

class FinancialDataProvider(ABC):
    @abstractmethod
    async def get_financial_statements(self, security_id: str, cik: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieves raw payloads and normalized financial statement facts."""
        pass

class MarketDataProvider(ABC):
    @abstractmethod
    async def get_latest_quote(self, security_id: str, ticker: str) -> Dict[str, Any]:
        """Retrieves current/latest available stock quote."""
        pass

    @abstractmethod
    async def get_historical_prices(self, security_id: str, ticker: str) -> List[Dict[str, Any]]:
        """Retrieves historical EOD price data."""
        pass
