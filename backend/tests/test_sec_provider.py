import pytest
from app.providers.sec_provider import SECProvider

@pytest.mark.asyncio
async def test_sec_provider_security_resolution():
    provider = SECProvider()
    res = await provider.resolve_security("AAPL", "NASDAQ")
    assert res is not None
    assert res["ticker"] == "AAPL"
    assert res["cik"] == "0000320193"
    assert res["exchange_id"] == "NASDAQ"
