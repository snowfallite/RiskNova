"""
e-disclosure.ru crawler service.
Uses Playwright to bypass Servicepipe JS challenge.
Pipeline: Playwright search → FileLister → httpx download → PDF parse → DB store
"""
import asyncio
import os
import re
import logging
import zipfile
import tempfile
from datetime import datetime, timezone
from typing import Optional, AsyncGenerator
from io import BytesIO

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from playwright.async_api import async_playwright, BrowserContext

try:
    import py7zr
    _HAS_PY7ZR = True
except ImportError:
    _HAS_PY7ZR = False

from src.models.disclosure import DisclosureCompany, DisclosureDocument, DisclosureFinancial
from src.utils.pdf_extractor import extract_pdf

logger = logging.getLogger(__name__)

_BASE_URL = "https://e-disclosure.ru"
_PORTAL_URL = f"{_BASE_URL}/portal"
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
       "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
_LAUNCH_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]

_DOC_TYPE_LABEL = {2: "Годовой", 3: "РСБУ", 4: "МСФО"}

# ── Label → metric mappings ───────────────────────────────────────────────────

# Keywords to match rows/lines in financial statements
_LABEL_MAP: dict[str, list[str]] = {
    "revenue": [
        "выручка по договорам", "выручка от реализации", "выручка от продаж",
        "revenue", "revenues",
    ],
    "gross_profit": ["валовая прибыль", "gross profit"],
    "operating_profit": [
        "операционная прибыль", "прибыль от продаж",
        "прибыль (убыток) от продаж",
        "operating profit", "operating income",
    ],
    "net_profit": [
        "прибыль за год", "чистая прибыль", "прибыль за период",
        "net profit", "net income", "profit for the year", "profit for the period",
    ],
    "ebitda": ["ebitda"],
    "total_assets": ["итого активов", "всего активов", "total assets", "активы итого"],
    "equity": [
        "итого капитал", "итого собственный капитал", "капитал и резервы",
        "total equity", "shareholders' equity",
    ],
    "long_term_debt": [
        "долгосрочные займы и кредиты", "долгосрочные заёмные", "долгосрочные заемные",
        "long-term borrowings", "non-current borrowings",
    ],
    "short_term_debt": [
        "краткосрочные займы и кредиты", "краткосрочные заёмные", "краткосрочные заемные",
        "short-term borrowings", "current borrowings",
    ],
    "operating_cash_flow": [
        "денежные потоки от текущей", "чистые денежные средства от текущей",
        "net cash from operating", "net cash generated from operating",
    ],
    "net_debt": ["чистый долг", "net debt"],
    "dividend_per_share": ["дивиденды на акцию", "dividend per share"],
}

# РСБУ form line codes (2110 = revenue etc.)
_RSBU_CODES: dict[str, list[str]] = {
    "revenue": ["2110"],
    "gross_profit": ["2100"],
    "operating_profit": ["2200"],
    "net_profit": ["2400"],
    "total_assets": ["1600"],
    "equity": ["1300"],
    "long_term_debt": ["1410"],
    "short_term_debt": ["1510"],
    "operating_cash_flow": ["4100"],
}

# Number pattern: thousands-separated (e.g. "25 562 050") or plain 5+ digit
_NUM_RE = re.compile(
    r"\(\s*(\d{1,3}(?:[\s\u00A0\u202F]\d{3})+|\d{5,})\s*\)"  # (negative)
    r"|(-?\d{1,3}(?:[\s\u00A0\u202F]\d{3})+)"                  # positive thousands-sep
    r"|(-?\d{6,})"                                              # plain 6+ digits
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _clean_number(raw: str) -> Optional[float]:
    if not raw:
        return None
    cleaned = re.sub(r"[\s\u00A0\u202F]", "", raw.strip()).replace(",", ".")
    m = re.search(r"-?[\d]+(?:\.\d+)?", cleaned)
    if not m:
        return None
    try:
        v = float(m.group())
        return None if abs(v) < 10 else v
    except ValueError:
        return None


def _detect_multiplier(text: str) -> float:
    # Check first 30 000 chars — unit declarations can be far into the document
    t = text[:30000].lower()
    if any(x in t for x in ["млрд руб", "в миллиардах", "billion rub"]):
        return 1_000_000_000.0
    if any(x in t for x in ["млн руб", "в миллионах", "million rub"]):
        return 1_000_000.0
    if any(x in t for x in ["тыс. руб", "в тысячах", "thousand rub",
                              "тысячах российских рублей", "тысячах рублей"]):
        return 1_000.0
    # РСБУ forms are always in тыс. рублей — if form codes are present, default to 1000
    if re.search(r"\b(2110|2400|1600|4100)\b", text[:50000]):
        return 1_000.0
    return 1.0


def _parse_period_year(period: str) -> Optional[int]:
    """
    '2024' → 2024
    '2025, 9 месяцев' → 2025
    '01.01.2024 - 31.12.2024' → 2024
    """
    m = re.search(r"20[12]\d", period)
    return int(m.group()) if m else None


# ── Main service ──────────────────────────────────────────────────────────────

class DisclosureCrawlerService:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # ── Playwright browser helpers ────────────────────────────────────────────

    @staticmethod
    async def _make_browser_context(playwright):
        browser = await playwright.chromium.launch(headless=True, args=_LAUNCH_ARGS)
        context = await browser.new_context(user_agent=_UA, locale="ru-RU")
        return browser, context

    @staticmethod
    async def _wait_for_page(page, timeout: int = 35000):
        """Wait until JS challenge resolves and real content is visible."""
        try:
            await page.wait_for_selector(
                "form, input[type='text'], table tbody tr, a[href*='FileLoad']",
                timeout=timeout,
            )
        except Exception:
            pass
        await asyncio.sleep(1)

    @staticmethod
    async def _context_cookies_for_httpx(context: BrowserContext) -> dict[str, str]:
        """Export Playwright cookies as a dict usable by httpx."""
        cookies = await context.cookies(urls=[_BASE_URL, _PORTAL_URL])
        return {c["name"]: c["value"] for c in cookies}

    # ── Module 1: Searcher ────────────────────────────────────────────────────

    async def _search_playwright(self, query: str, max_pages: int = 3) -> list[dict]:
        """Search e-disclosure.ru using Playwright (bypasses JS challenge).
        Follows pagination up to max_pages to find all matching companies."""
        results = []
        seen: set[int] = set()
        async with async_playwright() as p:
            browser, ctx = await self._make_browser_context(p)
            page = await ctx.new_page()
            try:
                await page.goto(f"{_BASE_URL}/poisk-po-kompaniyam",
                                wait_until="domcontentloaded", timeout=30000)
                await self._wait_for_page(page)

                # Fill search field (name="textfield")
                inp = await page.query_selector("input[name='textfield']") or \
                      await page.query_selector("input[type='text']")
                if not inp:
                    logger.warning("Search input not found on e-disclosure.ru")
                    return results

                await inp.fill(query)
                await inp.press("Enter")
                await self._wait_for_page(page)

                for _pg in range(max_pages):
                    html = await page.content()
                    soup = BeautifulSoup(html, "lxml")

                    for link in soup.find_all("a", href=re.compile(r"company\.aspx\?id=\d+", re.I)):
                        m = re.search(r"id=(\d+)", link["href"], re.I)
                        if not m:
                            continue
                        cid = int(m.group(1))
                        if cid in seen:
                            continue
                        seen.add(cid)
                        name = link.get_text(strip=True)
                        if not name:
                            continue
                        inn = ""
                        row = link.find_parent("tr")
                        if row:
                            inn_m = re.search(r"\b(\d{10}|\d{12})\b", row.get_text(" "))
                            if inn_m:
                                inn = inn_m.group(1)
                        results.append({"company_id": cid, "name": name, "inn": inn})

                    # Try to find and click "next page" link
                    if _pg < max_pages - 1:
                        next_link = await page.query_selector(
                            "a[href*='page=']:has-text('Следующая'), "
                            "a[href*='page=']:has-text('>>'), "
                            "a.next, a[rel='next']"
                        )
                        if not next_link:
                            break  # no more pages
                        await next_link.click()
                        await self._wait_for_page(page)
            finally:
                await browser.close()
        return results

    # ── Module 2: FileLister (Playwright) ─────────────────────────────────────

    async def _list_docs_playwright(
        self,
        company_id: int,
        doc_types: list[int],
        years: Optional[list[int]],
    ) -> tuple[list[dict], dict[str, str], str]:
        """
        Scrape files.aspx pages using Playwright.
        Returns (docs_list, httpx_cookies, inn_from_page).
        Each doc: {doc_type, year, title, url, period}
        """
        docs: list[dict] = []
        httpx_cookies: dict[str, str] = {}
        inn_from_page: str = ""

        async with async_playwright() as p:
            browser, ctx = await self._make_browser_context(p)
            page = await ctx.new_page()
            try:
                # Warm up on company page → establishes session + extract INN
                await page.goto(
                    f"{_PORTAL_URL}/company.aspx?id={company_id}",
                    wait_until="domcontentloaded", timeout=30000
                )
                await self._wait_for_page(page)
                company_html = await page.content()
                # INN is a 10-digit number shown on the company info page
                inn_m = re.search(r"\bИНН[:\s]*(\d{10})\b", company_html)
                if not inn_m:
                    inn_m = re.search(r"\b(\d{10})\b", company_html)
                if inn_m:
                    inn_from_page = inn_m.group(1)

                for dtype in doc_types:
                    url = f"{_PORTAL_URL}/files.aspx?id={company_id}&type={dtype}"
                    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    try:
                        await page.wait_for_selector(
                            "a[href*='FileLoad'], table tbody tr",
                            timeout=12000
                        )
                    except Exception:
                        pass
                    await asyncio.sleep(0.5)

                    html = await page.content()
                    soup = BeautifulSoup(html, "lxml")

                    for link in soup.find_all("a", href=re.compile(r"FileLoad\.ashx", re.I)):
                        href = link.get("href", "")
                        if not href.startswith("http"):
                            href = _BASE_URL + href

                        # Skip non-zip/7z files
                        link_text = link.get_text(strip=True).lower()
                        if not any(ext in link_text for ext in ["zip", "7z"]):
                            continue

                        # Get metadata from the parent row
                        row = link.find_parent("tr")
                        title = ""
                        period = ""
                        year = 0
                        if row:
                            cells = [c.get_text(strip=True) for c in row.find_all("td")]
                            title = cells[1] if len(cells) > 1 else ""
                            period = cells[2] if len(cells) > 2 else ""
                            if period:
                                year = _parse_period_year(period) or 0
                            # Fallback: extract year from title or link text
                            if not year:
                                for src in (title, link_text, href):
                                    y = _parse_period_year(src)
                                    if y:
                                        year = y
                                        break

                        if years and year and year not in years:
                            continue

                        docs.append({
                            "doc_type": dtype,
                            "year": year,
                            "period": period,
                            "title": title[:500],
                            "url": href,
                        })

                # Export cookies for httpx
                httpx_cookies = await self._context_cookies_for_httpx(ctx)
            finally:
                await browser.close()

        return docs, httpx_cookies, inn_from_page

    # ── Module 3+4: Download + Extract ───────────────────────────────────────

    @staticmethod
    def _download_and_extract_pdfs(url: str, cookies: dict[str, str]) -> list[bytes]:
        """Download ZIP/7Z archive, extract all PDF bytes."""
        pdf_bytes: list[bytes] = []
        try:
            with httpx.Client(
                headers={"User-Agent": _UA, "Referer": _BASE_URL},
                cookies=cookies,
                timeout=httpx.Timeout(120.0),
                follow_redirects=True,
            ) as client:
                resp = client.get(url)
                if resp.status_code != 200:
                    logger.warning("Download %s → %d", url, resp.status_code)
                    return []
                content_type = resp.headers.get("content-type", "")
                raw = resp.content

            # Detect format from header or URL
            is_7z = raw[:2] == b"7z" or b"7z" in url.lower().encode() or \
                    raw[:6] == b"\x37\x7a\xbc\xaf\x27\x1c"
            if is_7z:
                DisclosureCrawlerService._extract_7z(raw, pdf_bytes)
            else:
                DisclosureCrawlerService._extract_zip_recursive(BytesIO(raw), pdf_bytes)
        except Exception as exc:
            logger.warning("Download/extract %s failed: %s", url, exc)
        return pdf_bytes

    @staticmethod
    def _extract_zip_recursive(zip_content: BytesIO, out: list[bytes], depth: int = 0):
        if depth > 3:
            return
        try:
            with zipfile.ZipFile(zip_content) as zf:
                for name in zf.namelist():
                    lower = name.lower()
                    data = zf.read(name)
                    if lower.endswith(".pdf"):
                        out.append(data)
                    elif lower.endswith(".zip"):
                        DisclosureCrawlerService._extract_zip_recursive(
                            BytesIO(data), out, depth + 1
                        )
                    elif lower.endswith(".7z") and _HAS_PY7ZR:
                        DisclosureCrawlerService._extract_7z(data, out)
        except zipfile.BadZipFile:
            pass

    @staticmethod
    def _extract_7z(raw: bytes, out: list[bytes]):
        if not _HAS_PY7ZR:
            return
        try:
            with py7zr.SevenZipFile(BytesIO(raw), mode="r") as archive:
                # py7zr >= 0.20 uses readall(); older versions use read()
                extract_fn = getattr(archive, "readall", None) or getattr(archive, "read", None)
                if not extract_fn:
                    logger.warning("7z: no readall/read method found")
                    return
                for fname, bio in extract_fn().items():
                    if fname.lower().endswith(".pdf"):
                        out.append(bio.read())
        except Exception as exc:
            logger.warning("7z extract failed: %s", exc)

    # ── Module 5: PDF Parser ──────────────────────────────────────────────────

    @staticmethod
    def _parse_pdf_bytes(pdf_bytes: bytes) -> dict:
        """Extract text and tables from PDF bytes using the cascading extractor
        (pdfplumber → PyMuPDF → Tesseract OCR)."""
        result = extract_pdf(pdf_bytes)
        if result["method"] != "empty":
            logger.debug(
                "PDF parsed via %s: %d chars, %d pages",
                result["method"], len(result["text"]), result["pages"],
            )
        else:
            logger.warning("PDF extraction returned empty result for %d-byte document", len(pdf_bytes))
        return {"tables": result["tables"], "text": result["text"]}

    # ── Module 6: Financial Extractor ─────────────────────────────────────────

    @staticmethod
    def _nums_from_line(line: str) -> list[float]:
        """
        Extract properly-formatted numbers from one text line.
        Thousands-separated (e.g. '25 562 050') or plain 6+ digits.
        Parenthesized → negative. Single/double-digit note refs are skipped.
        """
        out: list[float] = []
        for m in _NUM_RE.finditer(line):
            if m.group(1):       # (negative)
                raw = m.group(1)
                val = -float(re.sub(r"[\s\u00A0\u202F]", "", raw))
            elif m.group(2):     # positive thousands-sep
                raw = m.group(2)
                val = float(re.sub(r"[\s\u00A0\u202F]", "", raw))
            else:                # plain 6+
                raw = m.group(3)
                val = float(raw.replace(" ", ""))
            out.append(val)
        return out

    @staticmethod
    def _extract_financials(parsed: dict, source: str = "РСБУ", doc_year: int = 0) -> dict[str, dict[int, float]]:
        """
        Returns {metric: {year: value}}.

        Strategy:
        1. Detect column years from document header text.
        2. Line-by-line label matching → extract all numbers → map to years.
        3. РСБУ line-code fallback (2110, 2400, etc.).
        4. pdfplumber table extraction for column-structured reports.
        """
        text = parsed.get("text", "") or ""
        tables = parsed.get("tables", []) or []
        results: dict[str, dict[int, float]] = {}
        multiplier = _detect_multiplier(text)

        # ── Detect column years from first 4000 chars ────────────────────────
        doc_years: list[int] = sorted(
            {int(m.group()) for m in re.finditer(r"\b20[12]\d\b", text[:4000])},
            reverse=True,
        )[:3]
        if not doc_years and doc_year:
            doc_years = [doc_year]

        # ── Line-by-line label matching ───────────────────────────────────────
        for line in text.split("\n"):
            if not line.strip():
                continue
            lower = line.lower()
            for metric, keywords in _LABEL_MAP.items():
                if any(kw in lower for kw in keywords):
                    nums = DisclosureCrawlerService._nums_from_line(line)
                    if not nums:
                        continue
                    if doc_years:
                        for i, yr in enumerate(doc_years):
                            if i < len(nums) and (metric not in results or yr not in results.get(metric, {})):
                                val = nums[i] * multiplier
                                if abs(val) >= 1:
                                    results.setdefault(metric, {})[yr] = val
                    else:
                        val = nums[0] * multiplier
                        if abs(val) >= 1:
                            results.setdefault(metric, {})[doc_year or 0] = val
                    break  # one metric match per line

        # ── РСБУ line-code fallback ───────────────────────────────────────────
        for metric, codes in _RSBU_CODES.items():
            if metric in results:
                continue
            for code in codes:
                pat = rf"(?:^|\s){code}\b[^\n]{{0,120}}"
                for m in re.finditer(pat, text, re.MULTILINE):
                    nums = DisclosureCrawlerService._nums_from_line(m.group())
                    if nums:
                        val = nums[0] * multiplier
                        if abs(val) >= 1:
                            results.setdefault(metric, {})[doc_year or 0] = val
                        break

        # ── Table-based (pdfplumber tables with year headers) ─────────────────
        for table in tables:
            if not table or len(table) < 2:
                continue
            header = table[0] or []
            year_cols: dict[int, int] = {}
            for ci, cell in enumerate(header):
                if cell:
                    ym = re.search(r"20[12]\d", str(cell))
                    if ym:
                        year_cols[ci] = int(ym.group())

            for row in table[1:]:
                if not row or not row[0]:
                    continue
                row_label = str(row[0]).lower().strip()
                for metric, keywords in _LABEL_MAP.items():
                    if not any(kw in row_label for kw in keywords):
                        continue
                    if year_cols:
                        for ci, yr in year_cols.items():
                            if ci < len(row) and row[ci]:
                                val = _clean_number(str(row[ci]))
                                if val is not None:
                                    results.setdefault(metric, {})[yr] = val * multiplier
                    else:
                        for cell in reversed(row[1:]):
                            if cell:
                                val = _clean_number(str(cell))
                                if val is not None:
                                    results.setdefault(metric, {})[doc_year or 0] = val * multiplier
                                    break
                    break  # one match per row

        return results

    # ── Public interface ──────────────────────────────────────────────────────

    @staticmethod
    def _clean_text(text: str) -> str:
        """Collapse excessive whitespace and remove bare page-number lines."""
        if not text:
            return ""
        text = re.sub(r'\n{3,}', '\n\n', text)
        lines = []
        for line in text.split('\n'):
            stripped = line.strip()
            # skip lines that are purely numeric/separator (page numbers)
            if stripped and re.fullmatch(r'[\d\s\-–—.]+', stripped) and len(stripped) < 15:
                continue
            lines.append(line)
        return '\n'.join(lines).strip()

    @staticmethod
    def _best_candidate(query: str, candidates: list[dict]) -> dict:
        """
        Pick the most relevant candidate from search results.
        Prefer: INN match > exact name > ПАО form > no subsidiary suffix > shortest.
        """
        q = query.strip()
        # INN is 10 digits
        if re.fullmatch(r"\d{10}", q):
            for c in candidates:
                if c.get("inn") == q:
                    return c
        # Normalise: strip legal form prefixes for comparison
        _legal = re.compile(r'^(?:ПАО|ОАО|ЗАО|АО|ООО)\s+[«"«]?', re.IGNORECASE)
        q_norm = _legal.sub("", q).strip().lower().strip('«»"\'')

        def _score(c: dict) -> tuple:
            name = c.get("name", "")
            n_norm = _legal.sub("", name).strip().lower().strip('«»"\'')
            exact = n_norm == q_norm
            # Prefer ПАО (public) over ОАО/АО/etc
            is_pao = name.startswith("ПАО") or "«ПАО" in name or '"ПАО' in name
            # Subsidiaries usually have "«Name»-Location" or "«Name» - Location"
            has_subsidiary_suffix = bool(re.search(r'[«"»].*?[«"»"]\s*-', name))
            return (not exact, not is_pao, has_subsidiary_suffix, len(name))

        return min(candidates, key=_score)

    async def search_edisclosure(self, query: str) -> list[dict]:
        return await self._search_playwright(query)

    async def crawl_company(
        self,
        query: str,
        doc_types: list[int] | None = None,
        years: list[int] | None = None,
        annual_only: bool = True,
        max_docs_per_type: int = 5,
    ) -> dict:
        if doc_types is None:
            doc_types = [3, 4]

        # Step 1: search
        candidates = await self._search_playwright(query)
        if not candidates:
            return {"error": f"Компания '{query}' не найдена на e-disclosure.ru"}

        candidate = self._best_candidate(query, candidates)
        # If ALL results look like subsidiaries and query isn't an INN,
        # e-disclosure.ru only returned subsidiaries (alphabetically, ПАО comes last).
        # Subsidiaries may use " - ", "- ", or "-" (no spaces) before the location suffix.
        _sub_re = re.compile(r'[«"»].*?[«"»"]\s*-')
        all_subsidiaries = all(_sub_re.search(c.get("name", "")) for c in candidates)
        subsidiary_warning: str | None = None
        if all_subsidiaries and not re.fullmatch(r"\d{10}", query.strip()):
            logger.warning(
                "search_returned_only_subsidiaries query=%s top=%s; "
                "try searching by INN for the parent company",
                query, candidate.get("name"),
            )
            subsidiary_warning = (
                f"Поиск по названию «{query}» вернул только дочерние компании. "
                "Для поиска головной компании используйте ИНН (например, 7706107510 для ПАО НК Роснефть)."
            )

        company_id: int = candidate["company_id"]
        name: str = candidate["name"]
        # INN from search results (often empty); resolved from company page below
        inn_search: str = candidate["inn"]

        # Step 2: pre-create company with temp INN so DB row exists before doc listing
        temp_inn = inn_search or f"eid{company_id}"
        res = await self.session.execute(
            select(DisclosureCompany).where(DisclosureCompany.inn == temp_inn)
        )
        company = res.scalar_one_or_none()
        if company is None:
            # Also check by company_id in case INN was resolved previously
            res2 = await self.session.execute(
                select(DisclosureCompany).where(DisclosureCompany.company_id == company_id)
            )
            company = res2.scalar_one_or_none()
        if company is None:
            company = DisclosureCompany(
                inn=temp_inn, name=name, company_id=company_id,
                crawled_at=datetime.now(timezone.utc),
            )
            self.session.add(company)
        else:
            company.name = name
            company.company_id = company_id
            company.crawled_at = datetime.now(timezone.utc)
        await self.session.flush()

        # Step 3: list documents (Playwright) — also extracts INN from company page
        docs, httpx_cookies, inn_from_page = await self._list_docs_playwright(company_id, doc_types, years)

        # Resolve final INN: company page > search result > eid fallback
        inn: str = inn_from_page or inn_search or f"eid{company_id}"
        if inn != company.inn:
            # Update company row with resolved INN (digits-only)
            old_inn = company.inn
            # Check if any other company already has this INN
            existing = await self.session.execute(
                select(DisclosureCompany).where(
                    DisclosureCompany.inn == inn,
                    DisclosureCompany.id != company.id,
                )
            )
            if not existing.scalar_one_or_none():
                old_inn = company.inn
                company.inn = inn
                await self.session.flush()
                # Re-link any documents saved under the old eid INN
                await self._relink_documents(old_inn, inn)
                inn = company.inn
            else:
                inn = company.inn  # keep existing
        logger.info("Found %d documents for %s (id=%d)", len(docs), name, company_id)

        # Limit scope: годовые only + cap per doc_type (avoids timeouts on large companies)
        if annual_only:
            annual_keywords = ("годовая", "годовой", "annual", "full year", "за год")
            annual_docs = [
                d for d in docs
                if any(kw in d["title"].lower() for kw in annual_keywords)
            ]
            # Fallback: if no годовые found, keep all (small company with only interim reports)
            if annual_docs:
                docs = annual_docs

        if max_docs_per_type:
            from collections import defaultdict
            by_type: dict[int, list] = defaultdict(list)
            for d in docs:
                by_type[d["doc_type"]].append(d)
            docs = []
            for dtype, type_docs in by_type.items():
                # Sort by year desc, take most recent N
                type_docs.sort(key=lambda x: x["year"], reverse=True)
                docs.extend(type_docs[:max_docs_per_type])

        logger.info("After filtering: %d documents to process", len(docs))

        # Upsert documents — deduplicate by URL (one row per physical file)
        seen_urls: set[str] = set()
        for doc in docs:
            url = doc.get("url") or ""
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            res2 = await self.session.execute(
                select(DisclosureDocument).where(DisclosureDocument.url == url)
            )
            if not res2.scalar_one_or_none():
                self.session.add(DisclosureDocument(
                    inn=inn,
                    doc_type=doc["doc_type"],
                    year=doc["year"],
                    title=doc["title"],
                    url=url,
                    crawled_at=datetime.now(timezone.utc),
                ))
                await self.session.flush()  # flush each one so next SELECT sees it

        # Step 4-6: download → parse → collect metrics in memory → store
        # Key: (metric, year, source) → value  (first-wins per doc priority)
        all_metrics: dict[tuple[str, int, str], float] = {}
        source_map = {2: "Годовой", 3: "РСБУ", 4: "МСФО"}

        for doc in docs:
            url = doc.get("url", "")
            if not url:
                continue
            source_label = source_map.get(doc["doc_type"], "РСБУ")
            try:
                pdf_bytes_list = await asyncio.to_thread(
                    self._download_and_extract_pdfs, url, httpx_cookies
                )
                for pdf_bytes in pdf_bytes_list:
                    parsed = await asyncio.to_thread(self._parse_pdf_bytes, pdf_bytes)
                    financials = await asyncio.to_thread(
                        self._extract_financials, parsed, source_label, doc["year"]
                    )
                    for metric, year_vals in financials.items():
                        for yr, value in year_vals.items():
                            actual_year = yr if yr > 0 else doc["year"]
                            if not actual_year:
                                continue
                            key = (metric, actual_year, source_label)
                            # Keep first (highest-priority doc) value; skip subsequent duplicates
                            if key not in all_metrics:
                                all_metrics[key] = value
            except Exception as exc:
                logger.warning("Failed to process %s: %s", url, exc)

        # Write deduplicated metrics to DB
        total_metrics = 0
        for (metric, actual_year, source_label), value in all_metrics.items():
            res3 = await self.session.execute(
                select(DisclosureFinancial).where(
                    and_(
                        DisclosureFinancial.inn == inn,
                        DisclosureFinancial.year == actual_year,
                        DisclosureFinancial.metric == metric,
                        DisclosureFinancial.source == source_label,
                    )
                )
            )
            fin = res3.scalar_one_or_none()
            if fin:
                fin.value = value
            else:
                self.session.add(DisclosureFinancial(
                    inn=inn,
                    year=actual_year,
                    metric=metric,
                    value=value,
                    source=source_label,
                ))
            total_metrics += 1
            await self.session.flush()  # flush one at a time — each SELECT sees previous inserts
        return {
            "company": name,
            "inn": inn,
            "company_id": company_id,
            "documents_found": len(docs),
            "metrics_extracted": total_metrics,
            "warning": subsidiary_warning,
        }

    async def crawl_company_stream(
        self,
        query: str,
        doc_types: list[int] | None = None,
        years: list[int] | None = None,
        annual_only: bool = True,
        max_docs_per_type: int = 5,
    ) -> AsyncGenerator[dict, None]:
        """Streaming version of crawl_company — yields progress events."""
        if doc_types is None:
            doc_types = [3, 4]

        yield {"type": "status", "step": "searching", "message": f"Ищу «{query}» на e-disclosure.ru..."}

        candidates = await self._search_playwright(query)
        if not candidates:
            yield {"type": "error", "step": "searching", "message": f"Компания «{query}» не найдена на e-disclosure.ru"}
            return

        candidate = self._best_candidate(query, candidates)
        _sub_re = re.compile(r'[«"»].*?[«"»"]\s*-')
        all_subsidiaries = all(_sub_re.search(c.get("name", "")) for c in candidates)
        subsidiary_warning: str | None = None
        if all_subsidiaries and not re.fullmatch(r"\d{10}", query.strip()):
            subsidiary_warning = (
                f"Поиск по названию «{query}» вернул только дочерние компании. "
                "Для поиска головной компании используйте ИНН."
            )

        company_id: int = candidate["company_id"]
        name: str = candidate["name"]
        inn_search: str = candidate["inn"]

        yield {"type": "status", "step": "found", "message": f"Найдено: {name}"}

        # Upsert company
        temp_inn = inn_search or f"eid{company_id}"
        res = await self.session.execute(
            select(DisclosureCompany).where(DisclosureCompany.inn == temp_inn)
        )
        company = res.scalar_one_or_none()
        if company is None:
            res2 = await self.session.execute(
                select(DisclosureCompany).where(DisclosureCompany.company_id == company_id)
            )
            company = res2.scalar_one_or_none()
        if company is None:
            company = DisclosureCompany(
                inn=temp_inn, name=name, company_id=company_id,
                crawled_at=datetime.now(timezone.utc),
            )
            self.session.add(company)
        else:
            company.name = name
            company.company_id = company_id
            company.crawled_at = datetime.now(timezone.utc)
        await self.session.flush()

        yield {"type": "status", "step": "listing", "message": "Получаю список документов..."}
        docs, httpx_cookies, inn_from_page = await self._list_docs_playwright(company_id, doc_types, years)

        inn: str = inn_from_page or inn_search or f"eid{company_id}"
        if inn != company.inn:
            existing = await self.session.execute(
                select(DisclosureCompany).where(
                    DisclosureCompany.inn == inn,
                    DisclosureCompany.id != company.id,
                )
            )
            if not existing.scalar_one_or_none():
                old_inn = company.inn
                company.inn = inn
                await self.session.flush()
                await self._relink_documents(old_inn, inn)
            else:
                inn = company.inn

        # Apply scope limits
        if annual_only:
            annual_keywords = ("годовая", "годовой", "annual", "full year", "за год")
            annual_docs = [d for d in docs if any(kw in d["title"].lower() for kw in annual_keywords)]
            if annual_docs:
                docs = annual_docs
        if max_docs_per_type:
            from collections import defaultdict
            by_type: dict[int, list] = defaultdict(list)
            for d in docs:
                by_type[d["doc_type"]].append(d)
            docs = []
            for dtype, type_docs in by_type.items():
                type_docs.sort(key=lambda x: x["year"], reverse=True)
                docs.extend(type_docs[:max_docs_per_type])

        yield {"type": "status", "step": "listed", "message": f"Найдено {len(docs)} документов для обработки", "total": len(docs)}

        # Save docs without text first
        seen_urls: set[str] = set()
        for doc in docs:
            url = doc.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            res2 = await self.session.execute(
                select(DisclosureDocument).where(DisclosureDocument.url == url)
            )
            if not res2.scalar_one_or_none():
                self.session.add(DisclosureDocument(
                    inn=inn, doc_type=doc["doc_type"], year=doc["year"],
                    title=doc["title"], url=url,
                    crawled_at=datetime.now(timezone.utc),
                ))
                await self.session.flush()

        # Download, extract and store full text
        docs_with_url = [d for d in docs if d.get("url")]
        total = len(docs_with_url)
        docs_processed = 0
        for i, doc in enumerate(docs_with_url):
            url = doc["url"]
            yield {
                "type": "progress", "step": "downloading",
                "message": f"Скачиваю {i + 1} из {total}: {doc['title'][:70]}",
                "current": i + 1, "total": total,
            }
            try:
                pdf_bytes_list = await asyncio.to_thread(
                    self._download_and_extract_pdfs, url, httpx_cookies
                )
                yield {
                    "type": "progress", "step": "extracting",
                    "message": f"Извлекаю текст {i + 1} из {total}: {doc['title'][:70]}",
                    "current": i + 1, "total": total,
                }
                full_text_parts = []
                for pdf_bytes in pdf_bytes_list:
                    parsed = await asyncio.to_thread(self._parse_pdf_bytes, pdf_bytes)
                    t = parsed.get("text", "")
                    if t:
                        full_text_parts.append(t)
                full_text = self._clean_text("\n\n".join(full_text_parts))

                # Update document with text
                res3 = await self.session.execute(
                    select(DisclosureDocument).where(DisclosureDocument.url == url)
                )
                doc_row = res3.scalar_one_or_none()
                if doc_row:
                    doc_row.text_content = full_text
                    await self.session.flush()
                docs_processed += 1
            except Exception as exc:
                logger.warning("Failed to process %s: %s", url, exc)

        await self.session.commit()
        yield {
            "type": "done",
            "step": "done",
            "message": f"Готово: {name}",
            "company": name,
            "inn": inn,
            "company_id": company_id,
            "documents_found": docs_processed,
            "warning": subsidiary_warning,
        }

    async def _relink_documents(self, old_inn: str, new_inn: str) -> None:
        """Update document INNs when company INN changes (eid → real INN)."""
        from sqlalchemy import update as sa_update
        await self.session.execute(
            sa_update(DisclosureDocument)
            .where(DisclosureDocument.inn == old_inn)
            .values(inn=new_inn)
        )
        await self.session.execute(
            sa_update(DisclosureFinancial)
            .where(DisclosureFinancial.inn == old_inn)
            .values(inn=new_inn)
        )
        await self.session.flush()

    async def reformat_document_stream(
        self, doc_id: int
    ) -> AsyncGenerator[dict, None]:
        """Use AI to reformat document text into clean readable form. Yields SSE events."""
        res = await self.session.execute(
            select(DisclosureDocument).where(DisclosureDocument.id == doc_id)
        )
        doc = res.scalar_one_or_none()
        if not doc:
            yield {"type": "error", "message": "Документ не найден"}
            return
        if not doc.text_content:
            yield {"type": "error", "message": "Документ не содержит текста — сначала запустите загрузку"}
            return

        yield {"type": "status", "message": "Подготавливаю текст..."}

        # Load AI config
        try:
            from src.repositories.ai_chat import AiConfigRepository
            from src.utils.encryption import decrypt
            config_repo = AiConfigRepository(self.session)
            config = await config_repo.get_active()
            if not config:
                yield {"type": "error", "message": "AI не настроен. Укажите ключ API в разделе Администрирование."}
                return

            api_key = decrypt(config.api_key_encrypted) if config.api_key_encrypted else None
            if not api_key:
                yield {"type": "error", "message": "AI API ключ не задан"}
                return
        except Exception as exc:
            yield {"type": "error", "message": f"Ошибка конфигурации AI: {exc}"}
            return

        # Truncate to a reasonable token budget (≈ 60k chars ≈ 15k tokens)
        MAX_CHARS = 60_000
        raw_text = doc.text_content[:MAX_CHARS]
        truncated = len(doc.text_content) > MAX_CHARS

        prompt = (
            "Ты получаешь текст финансового документа, извлечённый из PDF автоматически. "
            "Текст может содержать артефакты OCR, лишние переносы, склеенные слова и беспорядочное форматирование.\n\n"
            "Задача: приведи текст в удобочитаемый вид:\n"
            "- Восстанови структуру разделов (заголовки, подзаголовки)\n"
            "- Исправь очевидные артефакты форматирования, склеивание слов\n"
            "- Сохрани ВСЕ числа и финансовые данные без изменений\n"
            "- Убери повторяющиеся колонтитулы и номера страниц\n"
            "- Структурируй таблицы в читаемый текстовый формат\n"
            "- Не добавляй комментарии от себя, только отформатированный текст\n\n"
            f"Документ: {doc.title}\n\n"
            f"{'[ПРИМЕЧАНИЕ: текст обрезан до первых 60 000 символов]' if truncated else ''}\n\n"
            f"ТЕКСТ ДОКУМЕНТА:\n{raw_text}"
        )

        yield {"type": "status", "message": "Отправляю в AI..."}

        try:
            reformatted_parts: list[str] = []

            if config.provider == "openai":
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=api_key,
                                     base_url=config.api_base_url or None)
                stream = await client.chat.completions.create(
                    model=config.model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=config.max_tokens or 4096,
                    temperature=0.2,
                    stream=True,
                )
                async for chunk in stream:
                    delta = chunk.choices[0].delta.content or ""
                    if delta:
                        reformatted_parts.append(delta)
                        yield {"type": "chunk", "text": delta}

            elif config.provider == "anthropic":
                import anthropic
                client = anthropic.AsyncAnthropic(api_key=api_key)
                async with client.messages.stream(
                    model=config.model,
                    max_tokens=config.max_tokens or 4096,
                    messages=[{"role": "user", "content": prompt}],
                ) as stream:
                    async for text in stream.text_stream:
                        reformatted_parts.append(text)
                        yield {"type": "chunk", "text": text}
            else:
                yield {"type": "error", "message": f"Провайдер {config.provider} не поддерживает потоковый вывод"}
                return

            reformatted = "".join(reformatted_parts).strip()
            if reformatted:
                doc.text_content = reformatted
                await self.session.commit()
                yield {"type": "done", "message": "Текст обновлён", "text": reformatted}
            else:
                yield {"type": "error", "message": "AI вернул пустой ответ"}

        except Exception as exc:
            logger.warning("reformat_document_stream error: %s", exc)
            yield {"type": "error", "message": str(exc)}

    async def clear_all(self) -> int:
        """Delete all disclosure data. Returns number of companies deleted."""
        from sqlalchemy import delete as sa_delete
        r1 = await self.session.execute(sa_delete(DisclosureFinancial))
        r2 = await self.session.execute(sa_delete(DisclosureDocument))
        r3 = await self.session.execute(sa_delete(DisclosureCompany))
        await self.session.commit()
        return r3.rowcount or 0

    # ── Query helpers ─────────────────────────────────────────────────────────

    async def get_companies(self, skip: int = 0, limit: int = 100) -> list[DisclosureCompany]:
        res = await self.session.execute(
            select(DisclosureCompany).order_by(DisclosureCompany.name).offset(skip).limit(limit)
        )
        return list(res.scalars().all())

    async def get_company_by_inn(self, inn: str) -> Optional[DisclosureCompany]:
        res = await self.session.execute(
            select(DisclosureCompany).where(DisclosureCompany.inn == inn)
        )
        return res.scalar_one_or_none()

    async def get_documents(self, inn: str) -> list[DisclosureDocument]:
        res = await self.session.execute(
            select(DisclosureDocument)
            .where(DisclosureDocument.inn == inn)
            .order_by(DisclosureDocument.year.desc(), DisclosureDocument.doc_type)
        )
        return list(res.scalars().all())

    async def get_financials(self, inn: str) -> list[DisclosureFinancial]:
        res = await self.session.execute(
            select(DisclosureFinancial)
            .where(DisclosureFinancial.inn == inn)
            .order_by(DisclosureFinancial.year.desc(), DisclosureFinancial.metric)
        )
        return list(res.scalars().all())

    async def get_financials_for_agent(
        self,
        inn: str,
        metrics: list[str] | None = None,
        years: list[int] | None = None,
    ) -> dict[str, dict[int, float | None]]:
        stmt = select(DisclosureFinancial).where(DisclosureFinancial.inn == inn)
        if metrics:
            stmt = stmt.where(DisclosureFinancial.metric.in_(metrics))
        if years:
            stmt = stmt.where(DisclosureFinancial.year.in_(years))
        stmt = stmt.order_by(DisclosureFinancial.year, DisclosureFinancial.metric)
        res = await self.session.execute(stmt)
        out: dict[str, dict[int, float | None]] = {}
        for row in res.scalars().all():
            out.setdefault(row.metric, {})[row.year] = row.value
        return out
