from sqlalchemy import DateTime, Integer, Float, UniqueConstraint, String
from sqlalchemy import Unicode, UnicodeText, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from src.core.database import Base


class DisclosureCompany(Base):
    """Company found on e-disclosure.ru."""
    __tablename__ = "disclosure_companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inn: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(Unicode(500), nullable=False)
    company_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    crawled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<DisclosureCompany inn={self.inn} name={self.name}>"


class DisclosureDocument(Base):
    """Document (ZIP with PDFs) found for a company on e-disclosure.ru."""
    __tablename__ = "disclosure_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inn: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    doc_type: Mapped[int] = mapped_column(Integer, nullable=False)  # 2=annual, 3=РСБУ, 4=МСФО
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Unicode(500), nullable=False)
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True, unique=True)
    text_content: Mapped[str | None] = mapped_column(UnicodeText, nullable=True)
    crawled_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<DisclosureDocument inn={self.inn} year={self.year} type={self.doc_type}>"


class DisclosureFinancial(Base):
    """Parsed financial metric for a company/year."""
    __tablename__ = "disclosure_financials"
    __table_args__ = (
        UniqueConstraint("inn", "year", "metric", "source", name="uq_disclosure_fin"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inn: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    metric: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str | None] = mapped_column(Unicode(20), nullable=True)  # "РСБУ" / "МСФО"
    created_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<DisclosureFinancial inn={self.inn} year={self.year} metric={self.metric}>"
