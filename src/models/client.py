from sqlalchemy import Boolean, DateTime, Integer, String, Unicode, UnicodeText
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from src.core.database import Base


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(Unicode(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(UnicodeText, nullable=True)
    created_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    portfolios: Mapped[list["Portfolio"]] = relationship(
        "Portfolio", back_populates="client", lazy="noload"
    )

    def __repr__(self) -> str:
        return f"<Client id={self.id} name={self.full_name}>"
