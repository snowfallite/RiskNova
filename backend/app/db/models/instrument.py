import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class FinancialInstrument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "financial_instruments"

    issuer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("issuers.id", ondelete="SET NULL")
    )
    type_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("financial_instrument_types.id"), nullable=False
    )
    figi: Mapped[str | None] = mapped_column(String(20), unique=True)
    isin: Mapped[str | None] = mapped_column(String(12), unique=True)
    tinvest_uid: Mapped[str | None] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="RUB")
    lot_size: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    exchange: Mapped[str | None] = mapped_column(String(50))
    class_code: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    issuer = relationship("Issuer", back_populates="instruments")
    instrument_type = relationship("FinancialInstrumentType", lazy="joined")
    equity = relationship("Equity", back_populates="instrument", uselist=False, cascade="all, delete-orphan")
    bond = relationship("Bond", back_populates="instrument", uselist=False, cascade="all, delete-orphan")
    positions = relationship("PortfolioPosition", back_populates="instrument")


class Equity(Base):
    __tablename__ = "equities"

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("financial_instruments.id", ondelete="CASCADE"),
        primary_key=True,
    )
    ticker: Mapped[str] = mapped_column(String(20), nullable=False)
    lot: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    dividend_policy: Mapped[str | None] = mapped_column(Text)
    pe_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    pb_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    ps_ratio: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    ev_ebitda: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    beta: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    market_cap: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=text("NOW()"),
        nullable=False,
    )

    instrument = relationship("FinancialInstrument", back_populates="equity")
    dividends = relationship("Dividend", back_populates="equity", cascade="all, delete-orphan")


class Bond(Base):
    __tablename__ = "bonds"

    instrument_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("financial_instruments.id", ondelete="CASCADE"),
        primary_key=True,
    )
    bond_security_type_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("bond_security_types.id"), nullable=False
    )
    coupon_type_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("coupon_types.id")
    )
    face_value: Mapped[Decimal | None] = mapped_column(Numeric(19, 4))
    maturity_date: Mapped[date | None] = mapped_column(Date)
    has_amortization: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    coupon_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    coupon_frequency: Mapped[int | None] = mapped_column(SmallInteger)
    duration_years: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    ytm: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    accrued_interest: Mapped[Decimal | None] = mapped_column(Numeric(19, 4))
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=text("NOW()"),
        nullable=False,
    )

    instrument = relationship("FinancialInstrument", back_populates="bond")
    bond_security_type = relationship("BondSecurityType", lazy="joined")
    coupon_type_rel = relationship("CouponType", lazy="joined")
    coupons = relationship("Coupon", back_populates="bond", cascade="all, delete-orphan")


class Coupon(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "coupons"

    bond_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("bonds.instrument_id", ondelete="CASCADE"),
        nullable=False,
    )
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(19, 4))
    rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))

    bond = relationship("Bond", back_populates="coupons")


class Dividend(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "dividends"

    equity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("equities.instrument_id", ondelete="CASCADE"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="RUB")
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    record_date: Mapped[date | None] = mapped_column(Date)
    dividend_type: Mapped[str | None] = mapped_column(String(50))

    equity = relationship("Equity", back_populates="dividends")
