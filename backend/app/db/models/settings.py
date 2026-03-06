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
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.models.base import Base, UUIDPrimaryKeyMixin


class FinancialReport(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "financial_reports"

    issuer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("issuers.id", ondelete="CASCADE"),
        nullable=False,
    )
    report_type_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("financial_report_types.id"), nullable=False
    )
    responsible_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    revenue: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    gross_profit: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    ebitda: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    net_income: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    total_assets: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    total_debt: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    equity: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    operating_cash_flow: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    free_cash_flow: Mapped[Decimal | None] = mapped_column(Numeric(22, 2))
    period_start_date: Mapped[date | None] = mapped_column(Date)
    period_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=text("NOW()"),
        nullable=False,
    )

    issuer = relationship("Issuer", back_populates="financial_reports")
    report_type = relationship("FinancialReportType", lazy="joined")


class FinancialMetric(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "financial_metrics"
    __table_args__ = (
        UniqueConstraint("issuer_id", "calculation_date", name="uq_metrics_issuer_date"),
    )

    issuer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("issuers.id", ondelete="CASCADE"),
        nullable=False,
    )
    calculation_date: Mapped[date] = mapped_column(Date, nullable=False)
    roe: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    roa: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    net_margin: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    debt_to_equity: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    net_debt_ebitda: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    dividend_yield: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    payout_ratio: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))

    issuer = relationship("Issuer", back_populates="financial_metrics")


class DataProvider(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "data_providers"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(255))
    api_key: Mapped[str | None] = mapped_column(Text)
    port: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=text("NOW()"),
        nullable=False,
    )


class PlatformSetting(Base):
    __tablename__ = "platform_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str | None] = mapped_column(Text)
    is_secret: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    description: Mapped[str | None] = mapped_column(String(255))
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=text("NOW()"),
        nullable=False,
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
