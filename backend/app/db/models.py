import enum
import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, Date, DateTime, Enum, ForeignKey, Text, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db.session import Base

class DataQualityStatus(str, enum.Enum):
    VERIFIED = "VERIFIED"
    PROVIDER_REPORTED = "PROVIDER_REPORTED"
    DERIVED = "DERIVED"
    ESTIMATED = "ESTIMATED"
    STALE = "STALE"
    MISSING = "MISSING"

class StatementType(str, enum.Enum):
    INCOME_STATEMENT = "INCOME_STATEMENT"
    BALANCE_SHEET = "BALANCE_SHEET"
    CASH_FLOW = "CASH_FLOW"

class PeriodType(str, enum.Enum):
    ANNUAL = "ANNUAL"
    QUARTERLY = "QUARTERLY"
    TTM = "TTM"

class User(Base):
    __tablename__ = "users"

    id = Column(String(50), primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Exchange(Base):
    __tablename__ = "exchanges"

    id = Column(String(10), primary_key=True) # NASDAQ, NYSE, TSX, TSXV
    name = Column(String(100), nullable=False)
    country = Column(String(2), nullable=False) # US, CA
    currency = Column(String(3), nullable=False) # USD, CAD

    securities = relationship("Security", back_populates="exchange")

class Security(Base):
    __tablename__ = "securities"

    id = Column(String(50), primary_key=True) # e.g. AAPL:NASDAQ, SHOP:TSX
    ticker = Column(String(20), nullable=False, index=True)
    exchange_id = Column(String(10), ForeignKey("exchanges.id"), nullable=False)
    name = Column(String(255), nullable=False)
    cik = Column(String(10), nullable=True)
    figi = Column(String(12), nullable=True)
    currency = Column(String(3), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    exchange = relationship("Exchange", back_populates="securities")
    raw_payloads = relationship("RawPayload", back_populates="security")
    financial_statements = relationship("FinancialStatement", back_populates="security")
    market_prices = relationship("MarketPrice", back_populates="security")

    __table_args__ = (UniqueConstraint('ticker', 'exchange_id', name='uq_ticker_exchange'),)

class RawPayload(Base):
    __tablename__ = "raw_payloads"

    id = Column(String(50), primary_key=True)
    security_id = Column(String(50), ForeignKey("securities.id"), nullable=True)
    provider_id = Column(String(50), nullable=False)
    endpoint_url = Column(Text, nullable=False)
    http_status = Column(Integer, nullable=False)
    payload_hash = Column(String(64), nullable=False)
    raw_payload = Column(JSON, nullable=False)
    fetched_at = Column(DateTime, default=datetime.datetime.utcnow)

    security = relationship("Security", back_populates="raw_payloads")

class FinancialStatement(Base):
    __tablename__ = "financial_statements"

    id = Column(String(50), primary_key=True)
    security_id = Column(String(50), ForeignKey("securities.id"), nullable=False)
    raw_payload_id = Column(String(50), ForeignKey("raw_payloads.id"), nullable=True)
    provider_id = Column(String(50), nullable=False)
    quality_status = Column(String(20), default=DataQualityStatus.PROVIDER_REPORTED.value, nullable=False)
    statement_type = Column(String(30), nullable=False)
    period_type = Column(String(10), nullable=False)
    fiscal_year = Column(Integer, nullable=False)
    fiscal_period = Column(String(5), nullable=False) # FY, Q1, Q2, Q3, Q4
    period_end_date = Column(Date, nullable=False)
    filing_date = Column(Date, nullable=False)
    currency = Column(String(3), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    security = relationship("Security", back_populates="financial_statements")
    facts = relationship("FinancialFact", back_populates="statement", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint('security_id', 'statement_type', 'period_type', 'fiscal_year', 'fiscal_period', name='uq_statement'),
    )

class FinancialFact(Base):
    __tablename__ = "financial_facts"

    id = Column(String(50), primary_key=True)
    statement_id = Column(String(50), ForeignKey("financial_statements.id", ondelete="CASCADE"), nullable=False)
    concept_key = Column(String(100), nullable=False, index=True)
    raw_tag_name = Column(String(150), nullable=True)
    amount = Column(Float, nullable=True)
    quality_status = Column(String(20), default=DataQualityStatus.PROVIDER_REPORTED.value, nullable=False)
    unit = Column(String(15), default="USD")

    statement = relationship("FinancialStatement", back_populates="facts")

class MarketPrice(Base):
    __tablename__ = "market_prices"

    security_id = Column(String(50), ForeignKey("securities.id"), primary_key=True)
    price_date = Column(Date, primary_key=True)
    open_price = Column(Float, nullable=True)
    high_price = Column(Float, nullable=True)
    low_price = Column(Float, nullable=True)
    close_price = Column(Float, nullable=False)
    adjusted_close = Column(Float, nullable=False)
    volume = Column(Float, nullable=True)
    provider_id = Column(String(50), nullable=False)
    raw_payload_id = Column(String(50), ForeignKey("raw_payloads.id"), nullable=True)

    security = relationship("Security", back_populates="market_prices")
