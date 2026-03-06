from datetime import date

from sqlalchemy import Date, ForeignKey, Index, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Client(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "clients"
    __table_args__ = (
        Index(
            "ix_clients_fulltext",
            "first_name",
            "last_name",
            postgresql_using="gin",
            postgresql_ops={"first_name": "gin_trgm_ops", "last_name": "gin_trgm_ops"},
        ),
    )

    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    middle_name: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    birth_date: Mapped[date | None] = mapped_column(Date)
    risk_profile_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("risk_profiles.id", ondelete="SET NULL")
    )
    notes: Mapped[str | None] = mapped_column(Text)

    risk_profile = relationship("RiskProfile", lazy="joined")
    portfolios = relationship("Portfolio", back_populates="client", cascade="all, delete-orphan")
