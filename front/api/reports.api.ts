import { apiClient, TOKEN_KEY } from './client';

export interface ClientReport {
  id: number;
  client_id: number;
  generated_by: number | null;
  format: 'pdf' | 'excel';
  title: string;
  filename: string;
  created_date: string;
}

export class ReportsApi {
  async generate(
    clientId: number,
    format: 'pdf' | 'excel',
    dateFrom?: string,
    dateTo?: string,
  ): Promise<ClientReport> {
    return apiClient.post<ClientReport>(`/clients/${clientId}/reports`, {
      format,
      date_from: dateFrom || null,
      date_to: dateTo || null,
    });
  }

  async list(clientId: number): Promise<ClientReport[]> {
    return apiClient.get<ClientReport[]>(`/clients/${clientId}/reports`);
  }

  /** Returns the authenticated download URL for use in an iframe or anchor. */
  downloadUrl(reportId: number): string {
    return `/api/v1/reports/${reportId}/download`;
  }

  async remove(reportId: number): Promise<void> {
    return apiClient.delete(`/reports/${reportId}`);
  }

  /**
   * Fetch the report file as a Blob (with auth header) and return an object URL.
   * Use this for inline PDF viewing in an iframe.
   */
  async getBlobUrl(reportId: number): Promise<string> {
    const token = localStorage.getItem(TOKEN_KEY);
    const response = await fetch(`/api/v1/reports/${reportId}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) throw new Error(`Download failed: ${response.status}`);
    const blob = await response.blob();
    return URL.createObjectURL(blob);
  }

  /**
   * For Excel: returns { sheets, title } JSON for in-app rendering.
   * For PDF: returns a blob URL (same as getBlobUrl).
   */
  async getPreview(reportId: number, format: 'pdf' | 'excel'): Promise<
    | { type: 'pdf'; url: string }
    | { type: 'excel'; title: string; sheets: ExcelSheet[] }
  > {
    const token = localStorage.getItem(TOKEN_KEY);
    const response = await fetch(`/api/v1/reports/${reportId}/preview`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) throw new Error(`Preview failed: ${response.status}`);

    if (format === 'pdf') {
      const blob = await response.blob();
      return { type: 'pdf', url: URL.createObjectURL(blob) };
    }
    const data = await response.json();
    return { type: 'excel', title: data.title, sheets: data.sheets };
  }
}

export interface ExcelCell {
  v: string;
  bold: boolean;
  bg: string | null;
}

export interface ExcelSheet {
  name: string;
  rows: ExcelCell[][];
}

export const reportsApi = new ReportsApi();
