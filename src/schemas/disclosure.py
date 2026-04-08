from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class DisclosureCompanyResponse(BaseModel):
    id: int
    inn: str
    name: str
    company_id: Optional[int] = None
    crawled_at: Optional[datetime] = None
    created_date: datetime

    model_config = {"from_attributes": True}


class DisclosureDocumentResponse(BaseModel):
    id: int
    inn: str
    doc_type: int
    year: int
    title: str
    url: Optional[str] = None
    crawled_at: datetime
    text_content: Optional[str] = None

    model_config = {"from_attributes": True}


class DisclosureFinancialResponse(BaseModel):
    id: int
    inn: str
    year: int
    metric: str
    value: Optional[float] = None
    source: Optional[str] = None

    model_config = {"from_attributes": True}


class CrawlRequest(BaseModel):
    query: str  # INN or company name
    doc_types: list[int] = [3, 4]
    years: Optional[list[int]] = None
    annual_only: bool = True        # only годовые отчёты (faster for large companies)
    max_docs_per_type: int = 5      # cap files per doc_type to avoid timeouts


class CrawlResult(BaseModel):
    company: str
    inn: str
    company_id: int
    documents_found: int
    metrics_extracted: int
    warning: Optional[str] = None


class SearchCandidate(BaseModel):
    company_id: int
    name: str
    inn: str


class CrawlEvent(BaseModel):
    type: str  # "status" | "progress" | "done" | "error"
    step: Optional[str] = None  # "searching"|"found"|"listing"|"downloading"|"extracting"|"saving"
    message: str
    current: Optional[int] = None
    total: Optional[int] = None
    # present only when type=="done"
    company: Optional[str] = None
    inn: Optional[str] = None
    company_id: Optional[int] = None
    documents_found: Optional[int] = None
    warning: Optional[str] = None
