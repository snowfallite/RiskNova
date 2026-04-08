import { apiClient } from './client';

export interface DashboardStats {
  clients: number;
  portfolios: number;
  ai_sessions: number;
  aum: number;
}

export interface AumPoint {
  month: string;
  label: string;
  aum: number;
}

export interface MarketCandle {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  change_pct: number | null;
}

export type MarketSymbol = 'RGBI' | 'GLDRUB_TOM' | 'BRENT' | 'NG';

export interface MarketData {
  symbol: string;
  label: string;
  desc: string;
  candles: MarketCandle[];
}

// Keep ImoexCandle as alias for backward compat
export type ImoexCandle = MarketCandle;

export class DashboardApi {
  async getStats(): Promise<DashboardStats> {
    return apiClient.get<DashboardStats>('/dashboard/stats');
  }

  async getAumHistory(): Promise<{ history: AumPoint[] }> {
    return apiClient.get<{ history: AumPoint[] }>('/dashboard/aum-history');
  }

  async getImoex(days = 90): Promise<{ candles: ImoexCandle[] }> {
    return apiClient.get<{ candles: ImoexCandle[] }>('/dashboard/imoex', {
      params: { days },
    });
  }

  async getMarket(symbol: MarketSymbol, days = 90): Promise<MarketData> {
    return apiClient.get<MarketData>('/dashboard/market', {
      params: { symbol, days },
    });
  }
}

export const dashboardApi = new DashboardApi();
