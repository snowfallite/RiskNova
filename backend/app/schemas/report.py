from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from backend.app.schemas.common import OrmBase


class ReportGenerate(BaseModel):
    portfolio_id: str
    title: str
    report_type: str
    period_from: date
    period_to: date
    format: str = "web"


class ReportResponse(OrmBase):
    id: str
    portfolio_id: str
    created_by: str | None = None
    title: str
    report_type: str
    period_from: date
    period_to: date
    format: str
    status: str
    error_message: str | None = None
    file_path: str | None = None
    total_value: Decimal | None = None
    total_income: Decimal | None = None
    income_percent: Decimal | None = None
    created_at: datetime
