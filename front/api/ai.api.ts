import { apiClient, TOKEN_KEY } from './client';
import type {
  AiSession, AiSessionCreate,
  AiMessage,
  AiConfig, AiConfigUpdate,
  QuickAnalyzeRequest, QuickAnalyzeResponse,
} from '../types';

export type AiStreamEvent =
  | { type: 'tool_start'; tool: string; label: string }
  | { type: 'tool_end'; tool: string }
  | { type: 'crawl_progress'; step: string; message: string; current?: number | null; total?: number | null }
  | { type: 'message'; id: number; content: string; created_date: string; tokens_used?: number | null }
  | { type: 'title_update'; title: string }
  | { type: 'error'; message: string }
  | { type: 'done' };

export class AiApi {
  // Sessions
  async listSessions(): Promise<AiSession[]> {
    return apiClient.get<AiSession[]>('/ai/sessions');
  }

  async createSession(data: AiSessionCreate): Promise<AiSession> {
    return apiClient.post<AiSession>('/ai/sessions', data);
  }

  async getSession(id: number): Promise<AiSession> {
    return apiClient.get<AiSession>(`/ai/sessions/${id}`);
  }

  async deleteSession(id: number): Promise<void> {
    return apiClient.delete(`/ai/sessions/${id}`);
  }

  async updateSession(id: number, data: { title: string }): Promise<AiSession> {
    return apiClient.patch<AiSession>(`/ai/sessions/${id}`, data);
  }

  // Messages
  async getMessages(sessionId: number): Promise<AiMessage[]> {
    return apiClient.get<AiMessage[]>(`/ai/sessions/${sessionId}/messages`);
  }

  async sendMessage(sessionId: number, content: string): Promise<AiMessage> {
    return apiClient.post<AiMessage>(`/ai/sessions/${sessionId}/messages`, { content });
  }

  async streamMessage(
    sessionId: number,
    content: string,
    onEvent: (event: AiStreamEvent) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const token = localStorage.getItem(TOKEN_KEY);
    const response = await fetch(`/api/v1/ai/sessions/${sessionId}/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ content }),
      signal,
    });

    if (!response.ok || !response.body) {
      throw new Error(`Stream error: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    try {
      while (true) {
        if (signal?.aborted) break;
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        // SSE messages are separated by double newlines
        const parts = buffer.split('\n\n');
        buffer = parts.pop() ?? '';
        for (const part of parts) {
          const line = part.trim();
          if (line.startsWith('data: ')) {
            try {
              onEvent(JSON.parse(line.slice(6)) as AiStreamEvent);
            } catch {
              // ignore malformed events
            }
          }
        }
      }
    } finally {
      reader.cancel().catch(() => {});
    }
  }

  // Quick analysis
  async analyzeInstrument(req: QuickAnalyzeRequest): Promise<QuickAnalyzeResponse> {
    return apiClient.post<QuickAnalyzeResponse>('/ai/quick/analyze-instrument', req);
  }

  async analyzePortfolio(req: QuickAnalyzeRequest): Promise<QuickAnalyzeResponse> {
    return apiClient.post<QuickAnalyzeResponse>('/ai/quick/analyze-portfolio', req);
  }

  // Config (admin)
  async getConfig(): Promise<AiConfig> {
    return apiClient.get<AiConfig>('/admin/ai/config');
  }

  async updateConfig(data: AiConfigUpdate): Promise<AiConfig> {
    return apiClient.put<AiConfig>('/admin/ai/config', data);
  }

  async testConfig(): Promise<{ success: boolean; message: string }> {
    // Backend returns QuickAnalyzeResponse {content, tokens_used} — map to UI-friendly shape
    const res = await apiClient.post<QuickAnalyzeResponse>('/admin/ai/test', {});
    return { success: true, message: res.content?.slice(0, 200) ?? 'OK' };
  }
}

export const aiApi = new AiApi();
