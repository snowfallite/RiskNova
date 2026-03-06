import io
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.db.models.portfolio import Portfolio, PortfolioPosition
from backend.app.db.models.report import Report

logger = get_logger(__name__)


class ReportGenerator:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def generate(self, report: Report) -> None:
        portfolio = await self._session.get(Portfolio, report.portfolio_id)
        if not portfolio:
            raise ValueError("Portfolio not found")

        positions_result = await self._session.execute(
            select(PortfolioPosition)
            .options(joinedload(PortfolioPosition.instrument))
            .where(PortfolioPosition.portfolio_id == portfolio.id)
        )
        positions = positions_result.unique().scalars().all()

        total_value = sum(
            (p.quantity * p.avg_buy_price) for p in positions
        )
        report.total_value = total_value

        if report.format == "pdf":
            await self._generate_pdf(report, portfolio, positions)
        elif report.format == "xlsx":
            await self._generate_xlsx(report, portfolio, positions)
        elif report.format == "web":
            report.file_path = None
        else:
            raise ValueError(f"Unknown format: {report.format}")

    async def _generate_pdf(self, report: Report, portfolio: Portfolio, positions: list) -> None:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        storage = settings.storage / "reports"
        storage.mkdir(parents=True, exist_ok=True)
        file_path = storage / f"{report.id}.pdf"

        doc = SimpleDocTemplate(str(file_path), pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(report.title, styles["Title"]))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(
            f"Portfolio: {portfolio.name} | Period: {report.period_from} - {report.period_to}",
            styles["Normal"],
        ))
        elements.append(Spacer(1, 20))

        table_data = [["Instrument", "Quantity", "Avg Price", "Value"]]
        for pos in positions:
            inst = pos.instrument
            value = pos.quantity * pos.avg_buy_price
            table_data.append([
                inst.name if inst else "N/A",
                str(pos.quantity),
                str(pos.avg_buy_price),
                f"{value:,.2f}",
            ])

        if table_data:
            table = Table(table_data)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]))
            elements.append(table)

        elements.append(Spacer(1, 20))
        elements.append(Paragraph(
            f"Total Value: {report.total_value:,.2f} | Generated: {datetime.utcnow().isoformat()}",
            styles["Normal"],
        ))

        doc.build(elements)
        report.file_path = str(file_path)

    async def _generate_xlsx(self, report: Report, portfolio: Portfolio, positions: list) -> None:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        storage = settings.storage / "reports"
        storage.mkdir(parents=True, exist_ok=True)
        file_path = storage / f"{report.id}.xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = "Report"

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

        ws.append(["Report", report.title])
        ws.append(["Portfolio", portfolio.name])
        ws.append(["Period", f"{report.period_from} - {report.period_to}"])
        ws.append([])

        headers = ["Instrument", "FIGI", "Quantity", "Avg Price", "Value", "Currency"]
        ws.append(headers)
        for cell in ws[5]:
            cell.font = header_font
            cell.fill = header_fill

        for pos in positions:
            inst = pos.instrument
            value = pos.quantity * pos.avg_buy_price
            ws.append([
                inst.name if inst else "N/A",
                inst.figi if inst else "N/A",
                float(pos.quantity),
                float(pos.avg_buy_price),
                float(value),
                pos.currency,
            ])

        ws.append([])
        ws.append(["Total Value", "", "", "", float(report.total_value or 0)])

        for col in ws.columns:
            max_length = 0
            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[col[0].column_letter].width = min(max_length + 2, 40)

        wb.save(str(file_path))
        report.file_path = str(file_path)
