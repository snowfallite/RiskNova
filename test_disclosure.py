"""
Step-by-step debug script for e-disclosure.ru crawler.
Run: docker-compose exec api python test_disclosure.py
"""
import asyncio
import os
import re
import tempfile
import zipfile
from io import BytesIO
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, Page, BrowserContext

STEP = 7
QUERY = "Озон Фармацевтика"
COMPANY_ID = 39126

BASE_URL = "https://e-disclosure.ru"
PORTAL_URL = f"{BASE_URL}/portal"

LAUNCH_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


async def make_browser(p):
    browser = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
    context = await browser.new_context(user_agent=UA, locale="ru-RU")
    return browser, context


async def wait_for_real_page(page: Page, timeout: int = 35000):
    """
    Wait until servicepipe JS challenge resolves and real content loads.
    Challenge page has no forms. Real page has <form> or <input>.
    """
    try:
        await page.wait_for_selector(
            "form, input[type='text'], input[type='submit'], #ctl00",
            timeout=timeout,
        )
    except Exception as e:
        print(f"  [wait] {e} — continuing anyway")
        await asyncio.sleep(3)
    await asyncio.sleep(1)


# ── STEP 2: inspect form fields ──────────────────────────────────────────────

async def step2_inspect_form():
    print("=" * 60)
    print("STEP 2: Load search page, inspect form")
    print("=" * 60)
    async with async_playwright() as p:
        browser, ctx = await make_browser(p)
        page = await ctx.new_page()

        print(f"Goto {BASE_URL}/poisk-po-kompaniyam ...")
        await page.goto(f"{BASE_URL}/poisk-po-kompaniyam",
                        wait_until="domcontentloaded", timeout=30000)
        await wait_for_real_page(page)

        title = await page.title()
        url = page.url
        print(f"URL after wait: {url}")
        print(f"Title: {title!r}")

        html = await page.content()
        soup = BeautifulSoup(html, "lxml")

        print("\n-- <form> --")
        for form in soup.find_all("form"):
            print(f"  action={form.get('action')!r}  method={form.get('method')!r}")

        print("\n-- <input> fields --")
        for inp in soup.find_all("input"):
            print(f"  [{inp.get('type','text'):12s}] "
                  f"name={inp.get('name',''):55s} "
                  f"id={inp.get('id',''):40s} "
                  f"ph={inp.get('placeholder','')!r}")

        print("\n-- Browser cookies --")
        for c in await ctx.cookies():
            print(f"  {c['name']}={c['value'][:50]}  domain={c['domain']}")

        print("\nFirst 3000 chars:")
        print(html[:3000])
        await browser.close()


# ── STEP 3: fill + submit search ─────────────────────────────────────────────

async def step3_search():
    print("=" * 60)
    print(f"STEP 3: Search '{QUERY}'")
    print("=" * 60)
    async with async_playwright() as p:
        browser, ctx = await make_browser(p)
        page = await ctx.new_page()

        await page.goto(f"{BASE_URL}/poisk-po-kompaniyam",
                        wait_until="domcontentloaded", timeout=30000)
        await wait_for_real_page(page)
        print(f"Search page loaded. URL: {page.url}")

        # The search field is name="textfield" (found in STEP 2)
        search_input = await page.query_selector("input[name='textfield']")
        if not search_input:
            # Fallback: first visible text input
            search_input = await page.query_selector("input[type='text']")

        if search_input:
            await search_input.fill(QUERY)
            print(f"Filled textfield: {QUERY!r}")
        else:
            print("Search input not found!")
            await browser.close()
            return

        # Press Enter in the search field to trigger search
        print("Pressing Enter to submit search...")
        await search_input.press("Enter")

        await wait_for_real_page(page)
        print(f"Result URL: {page.url}")

        html = await page.content()
        soup = BeautifulSoup(html, "lxml")

        links = soup.find_all("a", href=re.compile(r"company\.aspx\?id=\d+", re.I))
        print(f"\nCompany links: {len(links)}")
        for link in links[:20]:
            m = re.search(r"id=(\d+)", link["href"])
            print(f"  id={m.group(1) if m else '?'}  name={link.get_text(strip=True)!r}")

        if not links:
            print("First 3000 chars:")
            print(html[:3000])

        await browser.close()


# ── STEP 4: files.aspx ───────────────────────────────────────────────────────

async def step4_files():
    print("=" * 60)
    print(f"STEP 4: files.aspx for company_id={COMPANY_ID}")
    print("=" * 60)
    async with async_playwright() as p:
        browser, ctx = await make_browser(p)
        page = await ctx.new_page()

        # Warm up on company page (establishes session cookies)
        company_url = f"{PORTAL_URL}/company.aspx?id={COMPANY_ID}"
        await page.goto(company_url, wait_until="domcontentloaded", timeout=30000)
        await wait_for_real_page(page)
        print(f"Company page: {page.url}")

        for doc_type, label in [(3, "РСБУ"), (4, "МСФО"), (2, "Годовой")]:
            url = f"{PORTAL_URL}/files.aspx?id={COMPANY_ID}&type={doc_type}"
            print(f"\n--- type={doc_type} ({label}) ---")
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await wait_for_real_page(page)

            html = await page.content()
            soup = BeautifulSoup(html, "lxml")

            zip_links = soup.find_all("a", href=re.compile(r"\.zip", re.I))
            print(f"  ZIP links: {len(zip_links)}")
            for link in zip_links[:8]:
                href = link.get("href", "")
                title = link.get_text(strip=True)
                yr = re.search(r"20[12]\d", title) or re.search(r"20[12]\d", href)
                print(f"    [{yr.group() if yr else '????'}] {title[:70]}")
                print(f"           {href[:120]}")

            if not zip_links:
                all_a = soup.find_all("a", href=True)
                print(f"  No ZIPs. All links ({len(all_a)}):")
                for link in all_a[:20]:
                    print(f"    {link.get('href','')[:80]!r} -> {link.get_text(strip=True)[:50]!r}")
                print("\n  First 2000 chars:")
                print(html[:2000])

            await asyncio.sleep(0.5)

        await browser.close()


# ── STEP 5: intercept XHR on files.aspx to find the real API ─────────────────

async def step5_intercept_xhr():
    print("=" * 60)
    print(f"STEP 5: Intercept XHR on files.aspx for company_id={COMPANY_ID}")
    print("=" * 60)
    async with async_playwright() as p:
        browser, ctx = await make_browser(p)
        page = await ctx.new_page()

        # Collect all network requests
        requests_log = []

        async def on_request(request):
            url = request.url
            # Log anything that isn't a static asset
            if not any(x in url for x in [".css", ".js", ".png", ".ico", ".gif", "yandex", "mail.ru", "top100", "rambler"]):
                requests_log.append({
                    "method": request.method,
                    "url": url,
                    "post_data": request.post_data,
                })

        page.on("request", on_request)

        # First warm up on company page
        company_url = f"{PORTAL_URL}/company.aspx?id={COMPANY_ID}"
        print(f"Loading company page...")
        await page.goto(company_url, wait_until="domcontentloaded", timeout=30000)
        await wait_for_real_page(page)
        print(f"Company page loaded. Requests so far: {len(requests_log)}")

        # Now load files.aspx for РСБУ (type=3)
        url = f"{PORTAL_URL}/files.aspx?id={COMPANY_ID}&type=3"
        print(f"\nLoading {url}")
        requests_log.clear()
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)

        # Wait up to 15s for JS to make API calls and render content
        try:
            await page.wait_for_selector(
                "a[href*='.zip'], table.table-files, .file-list, [class*='file'], "
                "table tbody tr td a",
                timeout=15000
            )
            print("File list element appeared!")
        except Exception:
            print("No file list element after 15s, dumping all requests...")

        await asyncio.sleep(2)  # let any last requests settle

        print(f"\nAll non-asset requests ({len(requests_log)}):")
        for r in requests_log:
            print(f"  [{r['method']}] {r['url']}")
            if r['post_data']:
                print(f"         POST data: {r['post_data'][:200]}")

        # Also dump full HTML to see what rendered
        html = await page.content()
        print(f"\nFull HTML length: {len(html)}")
        # Look for any download links
        soup = BeautifulSoup(html, "lxml")
        all_links = [a for a in soup.find_all("a", href=True)
                     if ".zip" in a.get("href","").lower() or
                        "download" in a.get("href","").lower() or
                        "file" in a.get("href","").lower()]
        print(f"\nDownload-looking links: {len(all_links)}")
        for link in all_links[:15]:
            print(f"  {link.get('href','')[:100]!r} -> {link.get_text(strip=True)[:60]!r}")

        # Check if page content changed significantly
        print("\nLast 2000 chars of HTML (where dynamic content usually is):")
        print(html[-2000:])

        await browser.close()


# ── STEP 6: parse full file table HTML ───────────────────────────────────────

async def step6_parse_file_table():
    print("=" * 60)
    print(f"STEP 6: Parse document table for company_id={COMPANY_ID}")
    print("=" * 60)
    async with async_playwright() as p:
        browser, ctx = await make_browser(p)
        page = await ctx.new_page()

        # Warm up
        await page.goto(f"{PORTAL_URL}/company.aspx?id={COMPANY_ID}",
                        wait_until="domcontentloaded", timeout=30000)
        await wait_for_real_page(page)

        for doc_type, label in [(3, "РСБУ"), (4, "МСФО"), (2, "Годовой")]:
            url = f"{PORTAL_URL}/files.aspx?id={COMPANY_ID}&type={doc_type}"
            print(f"\n{'='*40}")
            print(f"type={doc_type} ({label}): {url}")
            print('='*40)

            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            try:
                await page.wait_for_selector(
                    "a[href*='FileLoad'], a[href*='.zip'], table tbody tr",
                    timeout=12000
                )
            except Exception:
                print("Timeout waiting for file list")

            await asyncio.sleep(1)
            html = await page.content()
            soup = BeautifulSoup(html, "lxml")

            # Find all tables
            tables = soup.find_all("table")
            print(f"Tables on page: {len(tables)}")
            for ti, tbl in enumerate(tables):
                rows = tbl.find_all("tr")
                if len(rows) < 2:
                    continue
                print(f"\n  Table {ti}: {len(rows)} rows")
                # Print header
                header_cells = rows[0].find_all(["th", "td"])
                print(f"  Header: {[c.get_text(strip=True)[:30] for c in header_cells]}")
                # Print first 5 data rows
                for row in rows[1:6]:
                    cells = row.find_all("td")
                    cell_texts = [c.get_text(strip=True)[:40] for c in cells]
                    links = [a.get("href","")[:80] for a in row.find_all("a", href=True)]
                    print(f"  Row: {cell_texts}")
                    if links:
                        print(f"       links: {links}")

            # Find all FileLoad links directly
            file_links = soup.find_all("a", href=re.compile(r"FileLoad\.ashx", re.I))
            print(f"\nFileLoad links on page: {len(file_links)}")
            for link in file_links:
                href = link.get("href", "")
                text = link.get_text(strip=True)
                # Find parent row for context (date, title)
                row = link.find_parent("tr")
                if row:
                    row_cells = [c.get_text(strip=True)[:50] for c in row.find_all("td")]
                    print(f"  {href}")
                    print(f"  text={text!r}  row_cells={row_cells}")
                else:
                    print(f"  {href}  text={text!r}")

            await asyncio.sleep(0.5)

        await browser.close()


# ── STEP 7: full pipeline (no DB) ────────────────────────────────────────────

async def step7_full_pipeline():
    print("=" * 60)
    print(f"STEP 7: Full pipeline for company_id={COMPANY_ID}")
    print("=" * 60)

    import httpx

    try:
        import pdfplumber
        has_pdf = True
    except ImportError:
        has_pdf = False
        print("WARNING: pdfplumber not available")

    try:
        import py7zr
        has_7z = True
    except ImportError:
        has_7z = False
        print("WARNING: py7zr not available")

    docs = []
    httpx_cookies = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=LAUNCH_ARGS)
        ctx = await browser.new_context(user_agent=UA, locale="ru-RU")
        page = await ctx.new_page()

        # Warm up
        print(f"Loading company page...")
        await page.goto(f"{PORTAL_URL}/company.aspx?id={COMPANY_ID}",
                        wait_until="domcontentloaded", timeout=30000)
        await wait_for_real_page(page)

        # doc_types: 2=Годовой, 3=РСБУ, 4=МСФО
        for doc_type, label in [(3, "РСБУ"), (4, "МСФО"), (2, "Годовой")]:
            url = f"{PORTAL_URL}/files.aspx?id={COMPANY_ID}&type={doc_type}"
            print(f"\n--- Fetching type={doc_type} ({label}) ---")
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            try:
                await page.wait_for_selector(
                    "a[href*='FileLoad'], table tbody tr",
                    timeout=12000
                )
            except Exception:
                print("  Timeout waiting for file list")
            await asyncio.sleep(0.5)

            html = await page.content()
            soup = BeautifulSoup(html, "lxml")

            for link in soup.find_all("a", href=re.compile(r"FileLoad\.ashx", re.I)):
                href = link.get("href", "")
                if not href.startswith("http"):
                    href = BASE_URL + href

                link_text = link.get_text(strip=True).lower()
                # Only download archives
                if not any(ext in link_text for ext in ["zip", "7z"]):
                    continue

                row = link.find_parent("tr")
                title, period, year = "", "", 0
                if row:
                    cells = [c.get_text(strip=True) for c in row.find_all("td")]
                    if len(cells) > 1:
                        title = cells[1]
                    if len(cells) > 2:
                        period = cells[2]
                        m = re.search(r"20[12]\d", period)
                        if m:
                            year = int(m.group())

                docs.append({"doc_type": doc_type, "label": label,
                             "year": year, "period": period,
                             "title": title, "url": href,
                             "link_text": link_text})
                print(f"  [{year}] {title[:60]} | {link_text[:30]} | {href[-60:]}")

        # Export cookies for httpx
        raw_cookies = await ctx.cookies(urls=[BASE_URL, PORTAL_URL])
        httpx_cookies = {c["name"]: c["value"] for c in raw_cookies}
        print(f"\nExported {len(httpx_cookies)} cookies: {list(httpx_cookies.keys())}")
        await browser.close()

    if not docs:
        print("No documents found! Exiting.")
        return

    print(f"\nTotal documents found: {len(docs)}")

    # Prioritize годовая docs first (they're more likely to be text-based)
    def doc_priority(d):
        title_lower = d["title"].lower()
        # годовая РСБУ и МСФО first
        if "годовая" in title_lower and d["doc_type"] == 3:
            return (0, -d["year"])
        if "годовая" in title_lower and d["doc_type"] == 4:
            return (1, -d["year"])
        if d["doc_type"] == 4:
            return (2, -d["year"])
        if d["doc_type"] == 3:
            return (3, -d["year"])
        return (4, -d["year"])

    sorted_docs = sorted([d for d in docs if d["year"] > 0], key=doc_priority)
    if not sorted_docs:
        sorted_docs = docs
    print(f"\nWill try docs in this order:")
    for i, d in enumerate(sorted_docs[:8]):
        print(f"  {i+1}. [{d['year']}] type={d['doc_type']} {d['title'][:50]}")

    def extract_zip_recursive(data, pdf_out, depth=0):
        if depth > 3:
            return
        try:
            with zipfile.ZipFile(BytesIO(data)) as zf:
                print(f"  ZIP contents ({len(zf.namelist())} files): {[n[:50] for n in zf.namelist()[:20]]}")
                for name in zf.namelist():
                    lower = name.lower()
                    file_data = zf.read(name)
                    if lower.endswith(".pdf"):
                        pdf_out.append((name, file_data))
                        print(f"    PDF: {name} ({len(file_data)} bytes)")
                    elif lower.endswith(".zip"):
                        extract_zip_recursive(file_data, pdf_out, depth + 1)
                    elif lower.endswith(".7z") and has_7z:
                        extract_7z(file_data, pdf_out)
        except zipfile.BadZipFile as e:
            print(f"  BadZipFile: {e}")

    def extract_7z(data, pdf_out):
        if not has_7z:
            print("  py7zr not available, skipping .7z")
            return
        try:
            with py7zr.SevenZipFile(BytesIO(data), mode="r") as archive:
                names = archive.getnames()
                print(f"  7z contents ({len(names)} files): {names[:20]}")
                for fname, bio in archive.read().items():
                    if fname.lower().endswith(".pdf"):
                        content = bio.read()
                        pdf_out.append((fname, content))
                        print(f"    PDF: {fname} ({len(content)} bytes)")
        except Exception as e:
            print(f"  7z extract error: {e}")

    # Try docs one by one until we get text from a PDF
    all_financials = {}
    found_text_doc = False

    with httpx.Client(
        headers={"User-Agent": UA, "Referer": BASE_URL},
        cookies=httpx_cookies,
        timeout=httpx.Timeout(120.0),
        follow_redirects=True,
    ) as client:

        for attempt_idx, test_doc in enumerate(sorted_docs[:6]):
            print(f"\n{'='*60}")
            print(f"Attempt {attempt_idx+1}: [{test_doc['year']}] {test_doc['title']}")
            print(f"  URL: {test_doc['url']}")

            resp = client.get(test_doc["url"])
            print(f"  Status: {resp.status_code}, Size: {len(resp.content)} bytes")
            if resp.status_code != 200:
                continue

            raw_archive = resp.content
            is_7z = raw_archive[:6] == b"\x37\x7a\xbc\xaf\x27\x1c"
            is_zip = raw_archive[:2] == b"PK"
            print(f"  Format: {'7z' if is_7z else 'zip' if is_zip else 'unknown'} (magic: {raw_archive[:6].hex()})")

            pdf_bytes_list = []
            if is_7z:
                extract_7z(raw_archive, pdf_bytes_list)
            elif is_zip:
                extract_zip_recursive(raw_archive, pdf_bytes_list)
            else:
                print("  Unknown format, skipping")
                continue

            if not pdf_bytes_list:
                print("  No PDFs in archive")
                continue

            print(f"  PDFs extracted: {len(pdf_bytes_list)}")

            # Try to parse each PDF and find one with text
            for pdf_name, pdf_data in pdf_bytes_list:
                print(f"\n  Parsing: {pdf_name} ({len(pdf_data)} bytes)")
                if not has_pdf:
                    print("  pdfplumber not available")
                    break

                tables = []
                text_pages = []
                tmp_path = None
                try:
                    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                        tmp.write(pdf_data)
                        tmp_path = tmp.name
                    with pdfplumber.open(tmp_path) as pdf:
                        print(f"  Pages: {len(pdf.pages)}")
                        for pg in pdf.pages[:80]:
                            try:
                                t = pg.extract_tables()
                                if t:
                                    tables.extend(t)
                                txt = pg.extract_text()
                                if txt:
                                    text_pages.append(txt)
                            except Exception:
                                pass
                except Exception as e:
                    print(f"  PDF parse error: {e}")
                finally:
                    if tmp_path:
                        try:
                            os.unlink(tmp_path)
                        except Exception:
                            pass

                full_text = "\n".join(text_pages)
                print(f"  Text: {len(full_text)} chars, Tables: {len(tables)}")

                if len(full_text) < 200 and not tables:
                    print("  → Scanned PDF (no text), skipping")
                    continue

                found_text_doc = True
                # Show first 800 chars
                print(f"\n  First 800 chars:\n{full_text[:800]}")

                # Debug: print all extracted tables
                print(f"\n  === RAW TABLES ({len(tables)}) ===")
                for ti, tbl in enumerate(tables):
                    if not tbl:
                        continue
                    print(f"\n  -- Table {ti} ({len(tbl)} rows) --")
                    for ri, row in enumerate(tbl[:20]):
                        if row:
                            print(f"    row[{ri}]: {[str(c)[:40] if c else '' for c in row]}")

                # Show all occurrences of key financial terms
                print(f"\n  === ALL 'ВЫРУЧКА' OCCURRENCES ===")
                for m in re.finditer(r"(?i)выручк.{0,200}", full_text):
                    print(f"  pos={m.start()}: {m.group()[:200]!r}")

                print(f"\n  === ALL 'REVENUE' OCCURRENCES ===")
                for m in re.finditer(r"(?i)revenue.{0,200}", full_text):
                    print(f"  pos={m.start()}: {m.group()[:200]!r}")

                print(f"\n  === MULTIPLIER CONTEXT (first 5000 chars) ===")
                for kw in ["тыс", "млн", "млрд", "thousand", "million"]:
                    idx = full_text.lower().find(kw)
                    if idx >= 0:
                        print(f"  [{kw}] at {idx}: ...{full_text[max(0,idx-30):idx+100]!r}...")

                # Lines with numeric data (contain 5+ digit groups)
                print(f"\n  === LINES WITH NUMBERS ===")
                count = 0
                for line in full_text.split("\n"):
                    if re.search(r"\d[\d\s]{4,}\d", line) and count < 30:
                        print(f"  {line[:200]!r}")
                        count += 1

                break  # found a text PDF in this archive

            if found_text_doc:
                break  # stop trying more docs

    if not found_text_doc:
        print("\n\nAll tested docs are scanned PDFs — no text extractable!")
        print("Consider OCR (pytesseract) or check if XBRL/Excel files are available.")
        return

    # Parse PDFs and extract financials
    def clean_number(raw):
        import re as _re
        if not raw:
            return None
        cleaned = _re.sub(r"[\s\u00A0\u202F]", "", str(raw).strip()).replace(",", ".")
        m = _re.search(r"-?[\d]+(?:\.\d+)?", cleaned)
        if not m:
            return None
        try:
            v = float(m.group())
            return None if abs(v) < 10 else v
        except ValueError:
            return None

    def detect_multiplier(text):
        t = text[:3000].lower()
        if any(x in t for x in ["млрд руб", "в миллиардах", "billion"]):
            return 1_000_000_000.0, "млрд"
        if any(x in t for x in ["млн руб", "в миллионах", "million"]):
            return 1_000_000.0, "млн"
        if any(x in t for x in ["тыс. руб", "в тысячах", "thousand"]):
            return 1_000.0, "тыс"
        return 1.0, "units"

    # ── New extractor: line-by-line with thousands-separated number regex ──────
    LABEL_MAP = {
        "revenue":            ["выручка по договорам", "выручка от реализации", "выручка от продаж", "revenue"],
        "gross_profit":       ["валовая прибыль", "gross profit"],
        "operating_profit":   ["операционная прибыль", "прибыль от продаж", "прибыль (убыток) от продаж", "operating profit"],
        "net_profit":         ["прибыль за год", "чистая прибыль", "прибыль за период", "net profit", "profit for the year"],
        "ebitda":             ["ebitda"],
        "total_assets":       ["итого активов", "всего активов", "total assets", "активы итого"],
        "equity":             ["итого капитал", "итого собственный капитал", "капитал и резервы", "total equity"],
        "long_term_debt":     ["долгосрочные займы", "long-term borrowings", "non-current borrowings"],
        "short_term_debt":    ["краткосрочные займы", "short-term borrowings", "current borrowings"],
        "operating_cash_flow":["денежные потоки от текущей", "net cash from operating"],
        "net_debt":           ["чистый долг", "net debt"],
    }

    # Thousands-sep: "25 562 050"  Negative: "(13 860 702)"  Plain 6+: "1234567"
    NUM_RE = re.compile(
        r"\(\s*(\d{1,3}(?:\s\d{3})+|\d{5,})\s*\)"
        r"|(-?\d{1,3}(?:\s\d{3})+)"
        r"|(-?\d{6,})"
    )

    def nums_from_line(line):
        out = []
        for m in NUM_RE.finditer(line):
            if m.group(1):
                out.append(-float(m.group(1).replace(" ", "")))
            elif m.group(2):
                out.append(float(m.group(2).replace(" ", "")))
            else:
                out.append(float(m.group(3)))
        return out

    all_financials = {}

    for pdf_name, pdf_data in pdf_bytes_list[:3]:  # Limit to first 3 PDFs
        print(f"\n{'='*50}")
        print(f"Parsing PDF: {pdf_name} ({len(pdf_data)} bytes)")

        if not has_pdf:
            print("  pdfplumber not available, skipping")
            continue

        tables = []
        text_pages = []
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(pdf_data)
                tmp_path = tmp.name
            with pdfplumber.open(tmp_path) as pdf:
                print(f"  Pages: {len(pdf.pages)}")
                for pg in pdf.pages[:80]:
                    try:
                        t = pg.extract_tables()
                        if t:
                            tables.extend(t)
                        txt = pg.extract_text()
                        if txt:
                            text_pages.append(txt)
                    except Exception as e:
                        pass
        except Exception as e:
            print(f"  PDF parse error: {e}")
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass

        full_text = "\n".join(text_pages)
        multiplier, mult_label = detect_multiplier(full_text)

        # Detect years from header
        doc_years = sorted(
            {int(m.group()) for m in re.finditer(r"\b20[12]\d\b", full_text[:4000])},
            reverse=True
        )[:3]
        print(f"  Text: {len(full_text)} chars, Tables: {len(tables)}, Multiplier: {mult_label}, Years: {doc_years}")

        print(f"\n  --- Line-by-line extraction ---")
        for line in full_text.split("\n"):
            if not line.strip():
                continue
            lower = line.lower()
            for metric, keywords in LABEL_MAP.items():
                if any(kw in lower for kw in keywords):
                    nums = nums_from_line(line)
                    if not nums:
                        continue
                    if doc_years:
                        for i, yr in enumerate(doc_years):
                            if i < len(nums):
                                val = nums[i] * multiplier
                                key = f"{metric}_{yr}"
                                if key not in all_financials and abs(val) >= 1:
                                    all_financials[key] = val
                                    print(f"  {metric:25s} [{yr}] = {val:>20,.0f}  (line: {line[:80].strip()!r})")
                    else:
                        val = nums[0] * multiplier
                        if abs(val) >= 1:
                            all_financials[metric] = val
                            print(f"  {metric:25s} = {val:>20,.0f}")
                    break

    print(f"\n{'='*60}")
    print(f"SUMMARY — All extracted metrics ({len(all_financials)}):")
    for k, v in sorted(all_financials.items()):
        print(f"  {k:35s} = {v:>25,.0f}")


# ── Runner ────────────────────────────────────────────────────────────────────

async def main():
    print(f"\n>>> Running STEP {STEP}\n")
    await {
        2: step2_inspect_form,
        3: step3_search,
        4: step4_files,
        5: step5_intercept_xhr,
        6: step6_parse_file_table,
        7: step7_full_pipeline,
    }[STEP]()


if __name__ == "__main__":
    asyncio.run(main())
