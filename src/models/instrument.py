from sqlalchemy import String, DateTime, Integer, Unicode, UnicodeText
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from src.core.database import Base


class Issuer(Base):
    """Represents a company/issuer."""
    __tablename__ = "issuers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Unicode(255), nullable=False)
    sector: Mapped[str | None] = mapped_column(Unicode(100), nullable=True)
    country: Mapped[str | None] = mapped_column(Unicode(100), nullable=True)
    description: Mapped[str | None] = mapped_column(UnicodeText, nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<Issuer id={self.id} name={self.name}>"


class FinancialInstrument(Base):
    """Stores identifier data for financial instruments. Market data comes from broker API."""
    __tablename__ = "financial_instruments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uid: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    figi: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    isin: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    ticker: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    name: Mapped[str | None] = mapped_column(Unicode(255), nullable=True)
    instrument_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(10), nullable=True)
    lot_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issuer_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<FinancialInstrument uid={self.uid} ticker={self.ticker}>"
