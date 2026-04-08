import { apiClient, TOKEN_KEY } from './client';
import type {
  DisclosureCompany,
  DisclosureDocument,
  DisclosureFinancial,
  CrawlRequest,
  CrawlResult,
  SearchCandidate,
  CrawlEvent,
} from '../types';

export class DisclosureApi {
  async listCompanies(skip = 0, limit = 100): Promise<DisclosureCompany[]> {
    return apiClient.get<DisclosureCompany[]>('/disclosure/companies', {
      params: { skip, limit },
    });
  }

  async getCompany(inn: string): Promise<DisclosureCompany> {
    return apiClient.get<DisclosureCompany>(`/disclosure/companies/${inn}`);
  }

  async getDocuments(inn: string): Promise<DisclosureDocument[]> {
    return apiClient.get<DisclosureDocument[]>(`/disclosure/companies/${inn}/documents`);
  }

  async getFinancials(inn: string): Promise<DisclosureFinancial[]> {
    return apiClient.get<DisclosureFinancial[]>(`/disclosure/companies/${inn}/financials`);
  }

  async searchOnEdisclosure(q: string): Promise<SearchCandidate[]> {
    return apiClient.get<SearchCandidate[]>('/disclosure/search', { params: { q } });
  }

  async crawl(body: CrawlRequest): Promise<CrawlResult> {
    return apiClient.post<CrawlResult>('/disclosure/crawl', body);
  }

  async reformatStream(
    docId: number,
    onChunk: (text: string) => void,
    onDone: (fullText: string) => void,
    onError: (msg: string) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const token = localStorage.getItem(TOKEN_KEY) || '';
    const resp = await fetch(`/api/v1/disclosure/documents/${docId}/reformat`, {
      method: 'POST',
      headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      signal,
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      onError(err.detail || `HTTP ${resp.status}`);
      return;
    }
    const reader = resp.body!.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    let full = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split('\n\n');
      buf = parts.pop() ?? '';
      for (const part of parts) {
        const line = part.trim();
        if (!line.startsWith('data: ')) continue;
        try {
          const ev = JSON.parse(line.slice(6));
          if (ev.type === 'chunk') { full += ev.text; onChunk(ev.text); }
          else if (ev.type === 'done') onDone(ev.text ?? full);
          else if (ev.type === 'error') onError(ev.message);
        } catch { /* ignore */ }
      }
    }
  }

  async crawlStream(
    body: CrawlRequest,
    onEvent: (event: CrawlEvent) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const token = localStorage.getItem(TOKEN_KEY) || '';
    const resp = await fetch('/api/v1/disclosure/crawl/stream', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
      signal,
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    const reader = resp.body!.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const parts = buf.split('\n\n');
      buf = parts.pop() ?? '';
      for (const part of parts) {
        const line = part.trim();
        if (line.startsWith('data: ')) {
          try { onEvent(JSON.parse(line.slice(6))); } catch { /* ignore */ }
        }
      }
    }
  }
}

export const disclosureApi = new DisclosureApi();
