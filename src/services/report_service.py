"""
ReportService — generates PDF and Excel client reports with full financial analytics.
Uses reportlab for PDF and openpyxl for Excel.
"""
import asyncio
import io
import os
from datetime import datetime, timezone
from typing import Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models.client import Client
from src.models.portfolio import Portfolio, PortfolioPosition
from src.models.instrument import FinancialInstrument

REPORTS_DIR = os.environ.get("REPORTS_DIR", "/app/reports")

RISK_LABELS = {
    "conservative": "Консервативный",
    "moderate": "Умеренный",
    "aggressive": "Агрессивный",
}


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


# ── Data helpers ──────────────────────────────────────────────────────────────

async def _load_client_data(client_id: int, db: AsyncSession):
    """Return (client, portfolios, positions_by_portfolio, instruments_by_uid)."""
    res = await db.execute(select(Client).where(Client.id == client_id))
    client = res.scalar_one_or_none()
    if not client:
        raise ValueError(f"Client {client_id} not found")

    res = await db.execute(select(Portfolio).where(Portfolio.client_id == client_id))
    portfolios: Sequence[Portfolio] = res.scalars().all()

    portfolio_ids = [p.id for p in portfolios]
    positions_by_portfolio: dict[int, list[PortfolioPosition]] = {}
    all_uids: set[str] = set()

    if portfolio_ids:
        res = await db.execute(
            select(PortfolioPosition).where(
                PortfolioPosition.portfolio_id.in_(portfolio_ids)
            )
        )
        for pos in res.scalars().all():
            positions_by_portfolio.setdefault(pos.portfolio_id, []).append(pos)
            all_uids.add(pos.instrument_uid)

    instruments_by_uid: dict[str, FinancialInstrument] = {}
    if all_uids:
        res = await db.execute(
            select(FinancialInstrument).where(FinancialInstrument.uid.in_(all_uids))
        )
        for instr in res.scalars().all():
            instruments_by_uid[instr.uid] = instr

    return client, portfolios, positions_by_portfolio, instruments_by_uid


async def _fetch_prices(uids: set[str], broker) -> dict[str, float]:
    """Fetch current market prices for all UIDs. Returns {uid: price}."""
    if not broker or not uids:
        return {}
    try:
        tasks = {uid: broker.get_price(uid) for uid in uids}
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        prices: dict[str, float] = {}
        for uid, result in zip(tasks.keys(), results):
            if isinstance(result, Exception):
                continue
            price = result.get("price") if isinstance(result, dict) else None
            if price and price > 0:
                prices[uid] = float(price)
        return prices
    except Exception:
        return {}


def _compute_portfolio_metrics(
    positions: list[PortfolioPosition],
    prices: dict[str, float],
) -> dict:
    """Compute portfolio-level financial metrics."""
    total_cost = sum(p.quantity * p.avg_cost for p in positions)
    total_value = sum(
        p.quantity * prices.get(p.instrument_uid, p.avg_cost) for p in positions
    )
    total_pnl = total_value - total_cost
    pnl_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0.0
    return {
        "total_cost": total_cost,
        "total_value": total_value,
        "total_pnl": total_pnl,
        "pnl_pct": pnl_pct,
    }


# ── PDF font setup ────────────────────────────────────────────────────────────

_DEJAVU_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/DejaVuSans.ttf",
]
_DEJAVU_BOLD_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/DejaVuSans-Bold.ttf",
]
_FONT_CACHE_DIR = "/app/reports/.fonts"
_FONT_URL_NORMAL = "https://github.com/dejavu-fonts/dejavu-fonts/raw/refs/heads/master/ttf/DejaVuSans.ttf"
_FONT_URL_BOLD = "https://github.com/dejavu-fonts/dejavu-fonts/raw/refs/heads/master/ttf/DejaVuSans-Bold.ttf"


def _ensure_font_downloaded(url: str, dest: str) -> bool:
    if os.path.exists(dest):
        return True
    try:
        import urllib.request
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        urllib.request.urlretrieve(url, dest)
        return os.path.exists(dest)
    except Exception:
        return False


def _register_fonts() -> tuple[str, str]:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    normal_path = next((p for p in _DEJAVU_PATHS if os.path.exists(p)), None)
    bold_path = next((p for p in _DEJAVU_BOLD_PATHS if os.path.exists(p)), None)

    if not normal_path:
        cached_normal = os.path.join(_FONT_CACHE_DIR, "DejaVuSans.ttf")
        if _ensure_font_downloaded(_FONT_URL_NORMAL, cached_normal):
            normal_path = cached_normal
    if not bold_path:
        cached_bold = os.path.join(_FONT_CACHE_DIR, "DejaVuSans-Bold.ttf")
        if _ensure_font_downloaded(_FONT_URL_BOLD, cached_bold):
            bold_path = cached_bold

    if normal_path:
        try:
            pdfmetrics.registerFont(TTFont("DejaVuSans", normal_path))
            if bold_path:
                pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", bold_path))
                return "DejaVuSans", "DejaVuSans-Bold"
            return "DejaVuSans", "DejaVuSans"
        except Exception:
            pass
    return "Helvetica", "Helvetica-Bold"


# ── PDF Generation ────────────────────────────────────────────────────────────

def _generate_pdf(
    client,
    portfolios,
    positions_by_portfolio: dict,
    instruments_by_uid: dict,
    prices: dict[str, float],
    period_label: str | None = None,
) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether,
    )

    FONT, FONT_BOLD = _register_fonts()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=2 * cm, leftMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
    )

    # ── Color palette ──
    C_BLUE     = colors.HexColor("#007AFF")
    C_GREEN    = colors.HexColor("#34C759")
    C_RED      = colors.HexColor("#FF3B30")
    C_ORANGE   = colors.HexColor("#FF9500")
    C_DARK     = colors.HexColor("#1A1A1A")
    C_GRAY     = colors.HexColor("#666666")
    C_LGRAY    = colors.HexColor("#F5F5F7")
    C_LBLUE    = colors.HexColor("#E8F4FF")
    C_LGREEN   = colors.HexColor("#E8FAF0")
    C_WHITE    = colors.white
    C_HEADER_BG = colors.HexColor("#1C3A5E")  # dark navy for main headers

    def _style(name, size, color=C_DARK, bold=False, leading=None, sb=0, sa=4):
        return ParagraphStyle(
            name, fontName=FONT_BOLD if bold else FONT,
            fontSize=size, textColor=color,
            leading=leading or size * 1.4, spaceBefore=sb, spaceAfter=sa,
        )

    h1     = _style("h1", 22, C_DARK, bold=True, sa=4)
    h2     = _style("h2", 13, C_BLUE, bold=True, sb=12, sa=6)
    h3     = _style("h3", 11, C_DARK, bold=True, sb=8, sa=4)
    body   = _style("body", 10, C_DARK, leading=14)
    small  = _style("small", 9, C_GRAY, leading=12)
    pos_c  = _style("pos_c", 9, C_GREEN, bold=True)
    neg_c  = _style("neg_c", 9, C_RED, bold=True)

    def _table_style(hdr_color=C_BLUE, alt_color=C_LGRAY, foot=True):
        """Table style — ALWAYS sets explicit text color for every cell."""
        rules = [
            # Base font
            ("FONTNAME",    (0, 0), (-1, -1), FONT),
            ("FONTSIZE",    (0, 0), (-1, -1), 9),
            # Explicit text color for ALL cells (fixes white-text-on-white bug)
            ("TEXTCOLOR",   (0, 0), (-1, -1), C_DARK),
            # Header row
            ("FONTNAME",    (0, 0), (-1, 0), FONT_BOLD),
            ("BACKGROUND",  (0, 0), (-1, 0), hdr_color),
            ("TEXTCOLOR",   (0, 0), (-1, 0), C_WHITE),
            # Alternating row backgrounds (data rows only, not last)
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_WHITE, alt_color]),
            # Grid
            ("GRID",        (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
            # Alignment & padding
            ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING",  (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING",(0, 0), (-1, -1), 7),
        ]
        if foot:
            rules += [
                ("BACKGROUND", (0, -1), (-1, -1), C_LBLUE),
                ("FONTNAME",   (0, -1), (-1, -1), FONT_BOLD),
                ("TEXTCOLOR",  (0, -1), (-1, -1), C_DARK),  # explicit dark on foot
            ]
        return TableStyle(rules)

    def _pnl_str(v: float) -> str:
        sign = "+" if v >= 0 else ""
        return f"{sign}{v:,.2f}"

    def _pnl_pct_str(v: float) -> str:
        sign = "+" if v >= 0 else ""
        return f"{sign}{v:.2f}%"

    story = []

    # ══════════════════════════════════════════════════════════════════
    # HEADER
    # ══════════════════════════════════════════════════════════════════
    now_str = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
    story.append(Paragraph("RiskNova", _style("brand", 26, C_BLUE, bold=True)))
    story.append(Paragraph("Инвестиционная аналитическая платформа", small))
    story.append(Spacer(1, 0.3 * cm))
    story.append(HRFlowable(width="100%", thickness=2, color=C_BLUE))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Клиентский отчёт", h1))
    story.append(Paragraph(f"Сформирован: {now_str}", small))
    if period_label:
        story.append(Paragraph(f"Период отчёта: {period_label}", small))
    story.append(Spacer(1, 0.4 * cm))

    # ══════════════════════════════════════════════════════════════════
    # КЛИЕНТ
    # ══════════════════════════════════════════════════════════════════
    story.append(Paragraph("Информация о клиенте", h2))
    client_rows = [
        ["ФИО",              client.full_name],
        ["Email",            client.email or "—"],
        ["Телефон",          client.phone or "—"],
        ["Дата добавления",  client.created_date.strftime("%d.%m.%Y") if client.created_date else "—"],
    ]

    t = Table(client_rows, colWidths=[4.5 * cm, None])
    t.setStyle(TableStyle([
        ("FONTNAME",     (0, 0), (-1, -1), FONT),
        ("FONTNAME",     (0, 0), (0, -1), FONT_BOLD),
        ("FONTSIZE",     (0, 0), (-1, -1), 10),
        ("TEXTCOLOR",    (0, 0), (-1, -1), C_DARK),   # all cells dark by default
        ("TEXTCOLOR",    (0, 0), (0, -1), C_BLUE),    # left column blue labels
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [C_LBLUE, C_WHITE]),
        ("GRID",         (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5 * cm))

    if not portfolios:
        story.append(Paragraph("Портфели не найдены.", body))
        story.append(HRFlowable(width="100%", thickness=0.5, color=C_GRAY))
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph(
            "Отчёт сформирован автоматически платформой RiskNova.",
            small,
        ))
        doc.build(story)
        return buffer.getvalue()

    # ══════════════════════════════════════════════════════════════════
    # ИНВЕСТИЦИОННЫЙ ОБЗОР (агрегированный по всем портфелям)
    # ══════════════════════════════════════════════════════════════════
    story.append(Paragraph("Инвестиционный обзор", h2))

    grand_cost  = 0.0
    grand_value = 0.0
    grand_pnl   = 0.0
    grand_pos   = 0
    for p in portfolios:
        positions = positions_by_portfolio.get(p.id, [])
        m = _compute_portfolio_metrics(positions, prices)
        grand_cost  += m["total_cost"]
        grand_value += m["total_value"]
        grand_pnl   += m["total_pnl"]
        grand_pos   += len(positions)

    grand_pnl_pct = (grand_pnl / grand_cost * 100) if grand_cost > 0 else 0.0
    has_prices = bool(prices)

    overview_rows = [
        ["Показатель",             "Значение"],
        ["Всего портфелей",        str(len(portfolios))],
        ["Всего позиций",          str(grand_pos)],
        ["Вложено (по цене входа)", f"{grand_cost:,.2f} ₽"],
    ]
    if has_prices:
        overview_rows += [
            ["Текущая стоимость",       f"{grand_value:,.2f} ₽"],
            ["Доходность (P&L)",        _pnl_str(grand_pnl) + " ₽"],
            ["Доходность, %",           _pnl_pct_str(grand_pnl_pct)],
        ]
    else:
        overview_rows.append(["Текущие цены",  "недоступны (брокер не подключён)"])

    t_ov = Table(overview_rows, colWidths=[7 * cm, None])
    ts_ov = _table_style(hdr_color=C_HEADER_BG, alt_color=C_LGRAY, foot=False)
    # Color the P&L rows
    if has_prices:
        pnl_row_idx = len(overview_rows) - 2  # "Доходность (P&L)"
        pct_row_idx = len(overview_rows) - 1  # "Доходность, %"
        pnl_color = C_GREEN if grand_pnl >= 0 else C_RED
        ts_ov.add("TEXTCOLOR", (1, pnl_row_idx), (1, pnl_row_idx), pnl_color)
        ts_ov.add("TEXTCOLOR", (1, pct_row_idx), (1, pct_row_idx), pnl_color)
        ts_ov.add("FONTNAME",  (1, pnl_row_idx), (1, pct_row_idx), FONT_BOLD)
    t_ov.setStyle(ts_ov)
    story.append(t_ov)
    story.append(Spacer(1, 0.5 * cm))

    # ══════════════════════════════════════════════════════════════════
    # СВОДКА ПО ПОРТФЕЛЯМ
    # ══════════════════════════════════════════════════════════════════
    story.append(Paragraph("Сводка по портфелям", h2))

    if has_prices:
        sum_hdrs = ["Портфель", "Профиль риска", "Позиций", "Вложено", "Тек. стоимость", "P&L", "Доходность"]
        sum_widths = [4.5*cm, 3*cm, 1.5*cm, 3.3*cm, 3.3*cm, 2.8*cm, 2.4*cm]
    else:
        sum_hdrs = ["Портфель", "Профиль риска", "Позиций", "Вложено"]
        sum_widths = [6*cm, 4*cm, 2*cm, None]

    summary_rows = [sum_hdrs]
    for p in portfolios:
        positions = positions_by_portfolio.get(p.id, [])
        m = _compute_portfolio_metrics(positions, prices)
        row = [
            p.name,
            RISK_LABELS.get(p.risk_profile, p.risk_profile),
            str(len(positions)),
            f"{m['total_cost']:,.2f}",
        ]
        if has_prices:
            row += [
                f"{m['total_value']:,.2f}",
                _pnl_str(m["total_pnl"]),
                _pnl_pct_str(m["pnl_pct"]),
            ]
        summary_rows.append(row)

    # Totals row
    total_row = ["ИТОГО", "", str(grand_pos), f"{grand_cost:,.2f}"]
    if has_prices:
        total_row += [
            f"{grand_value:,.2f}",
            _pnl_str(grand_pnl),
            _pnl_pct_str(grand_pnl_pct),
        ]
    summary_rows.append(total_row)

    t_sum = Table(summary_rows, colWidths=sum_widths)
    ts_sum = _table_style(hdr_color=C_BLUE, foot=True)
    # Right-align numeric columns
    for col in range(2, len(sum_hdrs)):
        ts_sum.add("ALIGN", (col, 0), (col, -1), "RIGHT")
    # Color P&L column if present
    if has_prices:
        for row_idx, p in enumerate(portfolios, start=1):
            positions = positions_by_portfolio.get(p.id, [])
            m = _compute_portfolio_metrics(positions, prices)
            c = C_GREEN if m["total_pnl"] >= 0 else C_RED
            ts_sum.add("TEXTCOLOR", (5, row_idx), (6, row_idx), c)
        foot_c = C_GREEN if grand_pnl >= 0 else C_RED
        ts_sum.add("TEXTCOLOR", (5, -1), (6, -1), foot_c)
    t_sum.setStyle(ts_sum)
    story.append(t_sum)
    story.append(Spacer(1, 0.5 * cm))

    # ══════════════════════════════════════════════════════════════════
    # ДЕТАЛИЗАЦИЯ ПО ПОРТФЕЛЯМ
    # ══════════════════════════════════════════════════════════════════
    for p in portfolios:
        positions = positions_by_portfolio.get(p.id, [])
        if not positions:
            continue

        m = _compute_portfolio_metrics(positions, prices)

        block = []
        block.append(Paragraph(f"Портфель: {p.name}", h2))
        block.append(Paragraph(
            f"Профиль риска: {RISK_LABELS.get(p.risk_profile, p.risk_profile)}  ·  "
            f"Валюта: {p.currency}  ·  "
            f"Создан: {p.created_date.strftime('%d.%m.%Y') if p.created_date else '—'}",
            small,
        ))

        if p.description:
            block.append(Paragraph(f"Стратегия: {p.description}", small))

        block.append(Spacer(1, 0.2 * cm))

        # Portfolio summary mini-table
        if has_prices:
            mini_rows = [
                ["Вложено", f"{m['total_cost']:,.2f} ₽"],
                ["Текущая стоимость", f"{m['total_value']:,.2f} ₽"],
                ["P&L", _pnl_str(m["total_pnl"]) + " ₽"],
                ["Доходность", _pnl_pct_str(m["pnl_pct"])],
            ]
            t_mini = Table(mini_rows, colWidths=[4.5 * cm, None])
            pnl_color = C_GREEN if m["total_pnl"] >= 0 else C_RED
            t_mini.setStyle(TableStyle([
                ("FONTNAME",      (0, 0), (-1, -1), FONT),
                ("FONTNAME",      (0, 0), (0, -1), FONT_BOLD),
                ("FONTSIZE",      (0, 0), (-1, -1), 9),
                ("TEXTCOLOR",     (0, 0), (-1, -1), C_DARK),
                ("TEXTCOLOR",     (1, 2), (1, 3), pnl_color),
                ("FONTNAME",      (1, 2), (1, 3), FONT_BOLD),
                ("ROWBACKGROUNDS",(0, 0), (-1, -1), [C_LGREEN, C_WHITE]),
                ("GRID",          (0, 0), (-1, -1), 0.4, colors.HexColor("#D0D0D0")),
                ("TOPPADDING",    (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING",   (0, 0), (-1, -1), 8),
                ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
                ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ]))
            block.append(t_mini)
            block.append(Spacer(1, 0.25 * cm))

        # Positions table
        if has_prices:
            pos_hdrs = ["Инструмент", "Кол-во", "Ср. цена", "Тек. цена", "Стоимость", "P&L", "Дох.", "Вес"]
            col_widths = [4.5*cm, 1.8*cm, 2.5*cm, 2.5*cm, 2.8*cm, 2.5*cm, 1.8*cm, 1.4*cm]
        else:
            pos_hdrs = ["Инструмент", "Кол-во", "Ср. цена", "Стоимость", "Вес"]
            col_widths = [5.5*cm, 2*cm, 3*cm, 3*cm, 1.8*cm]

        pos_rows = [pos_hdrs]
        sorted_pos = sorted(positions, key=lambda x: -(x.quantity * prices.get(x.instrument_uid, x.avg_cost)))

        for pos in sorted_pos:
            instr = instruments_by_uid.get(pos.instrument_uid)
            label = (instr.ticker or instr.name or pos.instrument_uid[:20]) if instr else pos.instrument_uid[:20]
            cur_price = prices.get(pos.instrument_uid, pos.avg_cost)
            cost_basis = pos.quantity * pos.avg_cost
            cur_value = pos.quantity * cur_price
            pnl_v = cur_value - cost_basis
            pnl_p = (pnl_v / cost_basis * 100) if cost_basis > 0 else 0.0
            weight = (cur_value / m["total_value"] * 100) if m["total_value"] > 0 else 0.0

            if has_prices:
                row = [
                    label,
                    f"{pos.quantity:,}",
                    f"{pos.avg_cost:,.2f}",
                    f"{cur_price:,.2f}",
                    f"{cur_value:,.2f}",
                    _pnl_str(pnl_v),
                    _pnl_pct_str(pnl_p),
                    f"{weight:.1f}%",
                ]
            else:
                row = [
                    label,
                    f"{pos.quantity:,}",
                    f"{pos.avg_cost:,.2f}",
                    f"{cost_basis:,.2f}",
                    f"{(cost_basis / m['total_cost'] * 100) if m['total_cost'] > 0 else 0:.1f}%",
                ]
            pos_rows.append(row)

        # Totals
        if has_prices:
            pos_rows.append([
                "ИТОГО", "", "", "",
                f"{m['total_value']:,.2f}",
                _pnl_str(m["total_pnl"]),
                _pnl_pct_str(m["pnl_pct"]),
                "100%",
            ])
        else:
            pos_rows.append(["ИТОГО", "", "", f"{m['total_cost']:,.2f}", "100%"])

        t2 = Table(pos_rows, colWidths=col_widths)
        ts2 = _table_style(hdr_color=colors.HexColor("#34C759"), foot=True)
        # Right-align numeric columns (all except first)
        for col in range(1, len(pos_hdrs)):
            ts2.add("ALIGN", (col, 0), (col, -1), "RIGHT")
        # Color P&L cells
        if has_prices:
            for row_idx, pos in enumerate(sorted_pos, start=1):
                cur_price = prices.get(pos.instrument_uid, pos.avg_cost)
                pnl_v = pos.quantity * cur_price - pos.quantity * pos.avg_cost
                c = C_GREEN if pnl_v >= 0 else C_RED
                ts2.add("TEXTCOLOR", (5, row_idx), (6, row_idx), c)
            foot_c = C_GREEN if m["total_pnl"] >= 0 else C_RED
            ts2.add("TEXTCOLOR", (5, -1), (6, -1), foot_c)
        t2.setStyle(ts2)
        block.append(t2)
        block.append(Spacer(1, 0.4 * cm))
        story.append(KeepTogether(block))

    # ══════════════════════════════════════════════════════════════════
    # FOOTER
    # ══════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 0.5 * cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_GRAY))
    story.append(Spacer(1, 0.2 * cm))
    disclaimer = (
        "Данный отчёт сформирован автоматически платформой RiskNova. "
        "Текущие цены получены от брокерского API T-Bank Invest на момент генерации. "
        "Не является инвестиционной рекомендацией."
        if has_prices else
        "Данный отчёт сформирован автоматически платформой RiskNova. "
        "Стоимость указана по цене входа. Не является инвестиционной рекомендацией."
    )
    story.append(Paragraph(disclaimer, small))

    doc.build(story)
    return buffer.getvalue()


# ── Excel Generation ──────────────────────────────────────────────────────────

def _generate_excel(
    client,
    portfolios,
    positions_by_portfolio: dict,
    instruments_by_uid: dict,
    prices: dict[str, float],
    period_label: str | None = None,
) -> bytes:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # ── Palette (openpyxl uses ARGB without #, alpha FF) ──
    BLUE       = "FF007AFF"
    GREEN      = "FF34C759"
    RED        = "FFFF3B30"
    NAVY       = "FF1C3A5E"
    LBLUE      = "FFE8F4FF"
    LGREEN     = "FFE8FAF0"
    LRED       = "FFFFF0F0"
    LGRAY      = "FFF5F5F7"
    DARK       = "FF1A1A1A"
    GRAY       = "FF666666"
    WHITE      = "FFFFFFFF"

    thin = Border(
        left=Side(style="thin", color="FFD0D0D0"),
        right=Side(style="thin", color="FFD0D0D0"),
        top=Side(style="thin", color="FFD0D0D0"),
        bottom=Side(style="thin", color="FFD0D0D0"),
    )

    def hdr(cell, bg=NAVY):
        cell.font = Font(bold=True, color=WHITE[2:], size=10)  # openpyxl: no FF prefix for font color
        cell.fill = PatternFill("solid", fgColor=bg[2:])
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin

    def cell_style(cell, bg=WHITE, bold=False, align="left", color=DARK, fmt=None):
        cell.font = Font(bold=bold, color=color[2:], size=10)
        cell.fill = PatternFill("solid", fgColor=bg[2:])
        cell.alignment = Alignment(horizontal=align, vertical="center")
        cell.border = thin
        if fmt:
            cell.number_format = fmt

    def auto_width(ws, extra=3):
        for col in ws.columns:
            mx = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value:
                    mx = max(mx, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = min(mx + extra, 52)

    has_prices = bool(prices)
    now_str = datetime.now(timezone.utc).strftime("%d.%m.%Y %H:%M UTC")

    def _pnl_str(v):
        return f"{'+' if v >= 0 else ''}{v:,.2f}"
    def _pct_str(v):
        return f"{'+' if v >= 0 else ''}{v:.2f}%"

    # ════════════════════════════════════════════════════════
    # Sheet 1: Сводка
    # ════════════════════════════════════════════════════════
    ws = wb.create_sheet("Сводка")
    ws.freeze_panes = "A3"

    ws["A1"] = f"Клиентский отчёт RiskNova — {client.full_name}"
    ws["A1"].font = Font(bold=True, size=14, color=BLUE[2:])
    ws["A2"] = f"Сформирован: {now_str}"
    ws["A2"].font = Font(size=9, color=GRAY[2:])
    ws.row_dimensions[1].height = 22
    if period_label:
        ws["A3"] = f"Период отчёта: {period_label}"
        ws["A3"].font = Font(size=9, color=NAVY[2:])
    ws.append([])

    # Client info block
    ws.append(["Информация о клиенте"])
    ws.cell(ws.max_row, 1).font = Font(bold=True, size=11, color=NAVY[2:])
    info_rows = [
        ("ФИО",             client.full_name),
        ("Email",           client.email or "—"),
        ("Телефон",         client.phone or "—"),
        ("Дата добавления", client.created_date.strftime("%d.%m.%Y") if client.created_date else "—"),
    ]
    for k, v in info_rows:
        ws.append([k, v])
        r = ws.max_row
        cell_style(ws.cell(r, 1), bg=LBLUE, bold=True, color=BLUE)
        cell_style(ws.cell(r, 2), bg=LBLUE, color=DARK)
    ws.append([])

    # Investment overview
    grand_cost = grand_value = grand_pnl = 0.0
    grand_pos = 0
    for p in portfolios:
        positions = positions_by_portfolio.get(p.id, [])
        m = _compute_portfolio_metrics(positions, prices)
        grand_cost  += m["total_cost"]
        grand_value += m["total_value"]
        grand_pnl   += m["total_pnl"]
        grand_pos   += len(positions)
    grand_pnl_pct = (grand_pnl / grand_cost * 100) if grand_cost > 0 else 0.0

    ws.append(["Инвестиционный обзор"])
    ws.cell(ws.max_row, 1).font = Font(bold=True, size=11, color=NAVY[2:])
    overview = [
        ("Всего портфелей",         str(len(portfolios))),
        ("Всего позиций",            str(grand_pos)),
        ("Вложено",                  grand_cost),
    ]
    if has_prices:
        overview += [
            ("Текущая стоимость",    grand_value),
            ("P&L (прибыль/убыток)", grand_pnl),
            ("Доходность, %",        grand_pnl_pct / 100),
        ]
    for k, v in overview:
        ws.append([k, v])
        r = ws.max_row
        bg = LGREEN if k != "P&L (прибыль/убыток)" else (LGREEN if grand_pnl >= 0 else LRED)
        cell_style(ws.cell(r, 1), bg=bg, bold=True, color=NAVY)
        c2 = ws.cell(r, 2)
        if isinstance(v, float) and k not in ("Доходность, %",):
            cell_style(c2, bg=bg, align="right", fmt='#,##0.00 ₽')
            c2.value = v
        elif isinstance(v, float):
            cell_style(c2, bg=bg, align="right", fmt='0.00%')
            c2.value = v
        else:
            cell_style(c2, bg=bg, color=DARK)
        # Color P&L
        if k in ("P&L (прибыль/убыток)", "Доходность, %"):
            c2.font = Font(bold=True, size=10, color=(GREEN if grand_pnl >= 0 else RED)[2:])
    ws.append([])

    # Portfolios summary table
    ws.append(["Сводка по портфелям"])
    ws.cell(ws.max_row, 1).font = Font(bold=True, size=11, color=NAVY[2:])

    if has_prices:
        sum_hdrs = ["Портфель", "Профиль риска", "Валюта", "Позиций", "Вложено, ₽", "Тек. стоимость, ₽", "P&L, ₽", "Доходность"]
    else:
        sum_hdrs = ["Портфель", "Профиль риска", "Валюта", "Позиций", "Вложено, ₽"]

    ws.append(sum_hdrs)
    for ci, h in enumerate(sum_hdrs, 1):
        hdr(ws.cell(ws.max_row, ci), bg=NAVY)

    for row_num, p in enumerate(portfolios):
        positions = positions_by_portfolio.get(p.id, [])
        m = _compute_portfolio_metrics(positions, prices)
        bg = WHITE if row_num % 2 == 0 else LGRAY
        row_data = [
            p.name,
            RISK_LABELS.get(p.risk_profile, p.risk_profile),
            p.currency,
            len(positions),
            round(m["total_cost"], 2),
        ]
        if has_prices:
            row_data += [round(m["total_value"], 2), round(m["total_pnl"], 2), round(m["pnl_pct"] / 100, 4)]
        ws.append(row_data)
        r = ws.max_row
        for ci in range(1, len(sum_hdrs) + 1):
            c = ws.cell(r, ci)
            is_right = ci >= 4
            cell_style(c, bg=bg, align="right" if is_right else "left", color=DARK)
        if has_prices:
            ws.cell(r, 5).number_format = '#,##0.00'
            ws.cell(r, 6).number_format = '#,##0.00'
            pnl_color = GREEN if m["total_pnl"] >= 0 else RED
            ws.cell(r, 7).number_format = '+#,##0.00;-#,##0.00'
            ws.cell(r, 7).font = Font(bold=True, color=pnl_color[2:], size=10)
            ws.cell(r, 8).number_format = '+0.00%;-0.00%'
            ws.cell(r, 8).font = Font(bold=True, color=pnl_color[2:], size=10)
        else:
            ws.cell(r, 5).number_format = '#,##0.00'

    # Totals
    ws.append(["ИТОГО", "", "", grand_pos, round(grand_cost, 2)])
    r = ws.max_row
    for ci in range(1, len(sum_hdrs) + 1):
        cell_style(ws.cell(r, ci), bg=LBLUE, bold=True, align="right" if ci >= 4 else "left", color=NAVY)
    ws.cell(r, 5).number_format = '#,##0.00'
    if has_prices:
        ws.cell(r, 6).value = round(grand_value, 2)
        ws.cell(r, 6).number_format = '#,##0.00'
        ws.cell(r, 7).value = round(grand_pnl, 2)
        ws.cell(r, 7).number_format = '+#,##0.00;-#,##0.00'
        foot_color = GREEN if grand_pnl >= 0 else RED
        ws.cell(r, 7).font = Font(bold=True, color=foot_color[2:], size=10)
        ws.cell(r, 8).value = round(grand_pnl_pct / 100, 4)
        ws.cell(r, 8).number_format = '+0.00%;-0.00%'
        ws.cell(r, 8).font = Font(bold=True, color=foot_color[2:], size=10)

    auto_width(ws)

    # ════════════════════════════════════════════════════════
    # Per-portfolio sheets
    # ════════════════════════════════════════════════════════
    for p in portfolios:
        positions = positions_by_portfolio.get(p.id, [])
        safe_name = p.name[:31].replace("/","_").replace("\\","_").replace("*","_") \
                               .replace("[","_").replace("]","_").replace("?","_").replace(":","_")
        ws2 = wb.create_sheet(safe_name)
        ws2.freeze_panes = "A4"

        ws2["A1"] = f"Портфель: {p.name}"
        ws2["A1"].font = Font(bold=True, size=13, color=NAVY[2:])
        ws2["A2"] = (
            f"Профиль: {RISK_LABELS.get(p.risk_profile, p.risk_profile)}  |  "
            f"Валюта: {p.currency}  |  "
            f"Создан: {p.created_date.strftime('%d.%m.%Y') if p.created_date else '—'}"
        )
        ws2["A2"].font = Font(size=9, color=GRAY[2:])
        ws2.row_dimensions[1].height = 20
        ws2.append([])

        m = _compute_portfolio_metrics(positions, prices)

        if has_prices:
            pos_hdrs = ["Инструмент", "Тикер", "Кол-во", "Ср. цена", "Тек. цена", "Вложено, ₽", "Тек. стоимость, ₽", "P&L, ₽", "Доходность", "Вес в портфеле"]
        else:
            pos_hdrs = ["Инструмент", "Тикер", "UID", "Кол-во", "Ср. цена", "Вложено, ₽", "Вес в портфеле"]

        ws2.append(pos_hdrs)
        for ci, h in enumerate(pos_hdrs, 1):
            hdr(ws2.cell(ws2.max_row, ci), bg=GREEN)

        sorted_pos = sorted(positions, key=lambda x: -(x.quantity * prices.get(x.instrument_uid, x.avg_cost)))
        total_cur = 0.0
        total_cost_p = 0.0

        for row_num, pos in enumerate(sorted_pos):
            instr = instruments_by_uid.get(pos.instrument_uid)
            name = (instr.name or pos.instrument_uid) if instr else pos.instrument_uid
            ticker = (instr.ticker or "") if instr else ""
            cur_price = prices.get(pos.instrument_uid, pos.avg_cost)
            cost_basis = pos.quantity * pos.avg_cost
            cur_value = pos.quantity * cur_price
            pnl_v = cur_value - cost_basis
            pnl_p = (pnl_v / cost_basis) if cost_basis > 0 else 0.0
            weight = (cur_value / m["total_value"]) if m["total_value"] > 0 else 0.0
            total_cur += cur_value
            total_cost_p += cost_basis

            bg = WHITE if row_num % 2 == 0 else LGRAY

            if has_prices:
                row_data = [name, ticker, pos.quantity, round(pos.avg_cost, 4), round(cur_price, 4),
                            round(cost_basis, 2), round(cur_value, 2), round(pnl_v, 2), round(pnl_p, 4), round(weight, 4)]
            else:
                row_data = [name, ticker, pos.instrument_uid, pos.quantity, round(pos.avg_cost, 4),
                            round(cost_basis, 2), round(cost_basis / m["total_cost"] if m["total_cost"] > 0 else 0, 4)]

            ws2.append(row_data)
            r = ws2.max_row
            for ci in range(1, len(pos_hdrs) + 1):
                is_right = (ci > 2 if has_prices else ci > 2)
                cell_style(ws2.cell(r, ci), bg=bg, align="right" if is_right else "left", color=DARK)

            if has_prices:
                ws2.cell(r, 4).number_format = '#,##0.0000'
                ws2.cell(r, 5).number_format = '#,##0.0000'
                ws2.cell(r, 6).number_format = '#,##0.00'
                ws2.cell(r, 7).number_format = '#,##0.00'
                ws2.cell(r, 8).number_format = '+#,##0.00;-#,##0.00'
                ws2.cell(r, 9).number_format = '+0.00%;-0.00%'
                ws2.cell(r, 10).number_format = '0.00%'
                pnl_color = GREEN if pnl_v >= 0 else RED
                ws2.cell(r, 8).font = Font(bold=True, color=pnl_color[2:], size=10)
                ws2.cell(r, 9).font = Font(bold=True, color=pnl_color[2:], size=10)
            else:
                ws2.cell(r, 5).number_format = '#,##0.0000'
                ws2.cell(r, 6).number_format = '#,##0.00'
                ws2.cell(r, 7).number_format = '0.00%'

        # Totals row
        if positions:
            total_pnl_p = total_cur - total_cost_p
            total_pnl_pct_p = (total_pnl_p / total_cost_p) if total_cost_p > 0 else 0.0
            if has_prices:
                ws2.append(["ИТОГО", "", "", "", "", round(total_cost_p, 2), round(total_cur, 2),
                             round(total_pnl_p, 2), round(total_pnl_pct_p, 4), 1.0])
            else:
                ws2.append(["ИТОГО", "", "", "", "", round(total_cost_p, 2), 1.0])
            r = ws2.max_row
            for ci in range(1, len(pos_hdrs) + 1):
                cell_style(ws2.cell(r, ci), bg=LBLUE, bold=True,
                           align="right" if ci > 2 else "left", color=NAVY)
            if has_prices:
                ws2.cell(r, 6).number_format = '#,##0.00'
                ws2.cell(r, 7).number_format = '#,##0.00'
                ws2.cell(r, 8).number_format = '+#,##0.00;-#,##0.00'
                ws2.cell(r, 9).number_format = '+0.00%;-0.00%'
                ws2.cell(r, 10).number_format = '0.00%'
                foot_c = GREEN if total_pnl_p >= 0 else RED
                ws2.cell(r, 8).font = Font(bold=True, color=foot_c[2:], size=10)
                ws2.cell(r, 9).font = Font(bold=True, color=foot_c[2:], size=10)

        auto_width(ws2)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


# ── Public API ────────────────────────────────────────────────────────────────

async def generate_report(
    client_id: int,
    fmt: str,
    db: AsyncSession,
    generated_by: int | None = None,
    broker=None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> tuple[str, str, bytes]:
    """
    Generate a report for the given client.
    Returns (filename, title, file_bytes).
    date_from / date_to: YYYY-MM-DD strings, included in report header.
    """
    client, portfolios, positions_by_portfolio, instruments_by_uid = await _load_client_data(
        client_id, db
    )

    # Fetch current prices if broker is available
    all_uids: set[str] = set()
    for positions in positions_by_portfolio.values():
        for pos in positions:
            all_uids.add(pos.instrument_uid)

    prices = await _fetch_prices(all_uids, broker)

    # Build period label
    def _fmt_date(s: str | None) -> str:
        if not s:
            return ""
        try:
            from datetime import date
            return date.fromisoformat(s).strftime("%d.%m.%Y")
        except Exception:
            return s

    period_label: str | None = None
    if date_from or date_to:
        d_from = _fmt_date(date_from) or "—"
        d_to = _fmt_date(date_to) or "—"
        period_label = f"{d_from} — {d_to}"

    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y%m%d_%H%M%S")
    period_suffix = f" ({period_label})" if period_label else ""
    title = f"Отчёт по клиенту {client.full_name} от {now.strftime('%d.%m.%Y')}{period_suffix}"

    if fmt == "pdf":
        data = _generate_pdf(
            client, portfolios, positions_by_portfolio, instruments_by_uid, prices,
            period_label=period_label,
        )
        filename = f"report_{client_id}_{date_str}.pdf"
    elif fmt == "excel":
        data = _generate_excel(
            client, portfolios, positions_by_portfolio, instruments_by_uid, prices,
            period_label=period_label,
        )
        filename = f"report_{client_id}_{date_str}.xlsx"
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    client_dir = os.path.join(REPORTS_DIR, str(client_id))
    _ensure_dir(client_dir)
    file_path = os.path.join(client_dir, filename)
    with open(file_path, "wb") as f:
        f.write(data)

    return filename, title, file_path
