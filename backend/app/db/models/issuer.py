from sqlalchemy import ForeignKey, Index, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Issuer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "issuers"
    __table_args__ = (
        Index(
            "ix_issuers_fulltext",
            "full_name",
            "short_name",
            postgresql_using="gin",
            postgresql_ops={"full_name": "gin_trgm_ops", "short_name": "gin_trgm_ops"},
        ),
    )

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    short_name: Mapped[str] = mapped_column(String(100), nullable=False)
    ticker: Mapped[str | None] = mapped_column(String(20))
    isin: Mapped[str | None] = mapped_column(String(12), unique=True)
    sector_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("sectors.id", ondelete="SET NULL")
    )
    country: Mapped[str] = mapped_column(String(100), nullable=False, default="Россия")
    description: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(String(255))

    sector = relationship("Sector", lazy="joined")
    instruments = relationship("FinancialInstrument", back_populates="issuer")
    financial_reports = relationship("FinancialReport", back_populates="issuer", cascade="all, delete-orphan")
    financial_metrics = relationship("FinancialMetric", back_populates="issuer", cascade="all, delete-orphan")
