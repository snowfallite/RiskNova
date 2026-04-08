import { apiClient } from './client';
import type {
  Portfolio, PortfolioCreate, PortfolioUpdate,
  Position, PositionCreate, PositionUpdate,
  PortfolioAnalytics, RiskMetrics, FullRiskMetrics,
  PaginatedResponse,
} from '../types';

export class PortfoliosApi {
  async list(clientId?: number, page = 1, pageSize = 20): Promise<PaginatedResponse<Portfolio>> {
    return apiClient.get<PaginatedResponse<Portfolio>>('/portfolios', {
      params: { client_id: clientId, page, page_size: pageSize },
    });
  }

  async get(id: number): Promise<Portfolio> {
    return apiClient.get<Portfolio>(`/portfolios/${id}`);
  }

  async create(data: PortfolioCreate): Promise<Portfolio> {
    return apiClient.post<Portfolio>('/portfolios', data);
  }

  async update(id: number, data: PortfolioUpdate): Promise<Portfolio> {
    return apiClient.put<Portfolio>(`/portfolios/${id}`, data);
  }

  async remove(id: number): Promise<void> {
    return apiClient.delete(`/portfolios/${id}`);
  }

  // Positions
  async getPositions(portfolioId: number): Promise<Position[]> {
    return apiClient.get<Position[]>(`/portfolios/${portfolioId}/positions`);
  }

  async addPosition(portfolioId: number, data: PositionCreate): Promise<Position> {
    return apiClient.post<Position>(`/portfolios/${portfolioId}/positions`, data);
  }

  async updatePosition(portfolioId: number, posId: number, data: PositionUpdate): Promise<Position> {
    return apiClient.put<Position>(`/portfolios/${portfolioId}/positions/${posId}`, data);
  }

  async removePosition(portfolioId: number, posId: number): Promise<void> {
    return apiClient.delete(`/portfolios/${portfolioId}/positions/${posId}`);
  }

  // Analytics
  async getAnalytics(portfolioId: number, forceRefresh = false): Promise<PortfolioAnalytics> {
    return apiClient.get<PortfolioAnalytics>(`/portfolios/${portfolioId}/analytics`, {
      params: forceRefresh ? { force_refresh: true } : undefined,
    });
  }

  async getRisk(portfolioId: number): Promise<RiskMetrics> {
    return apiClient.get<RiskMetrics>(`/portfolios/${portfolioId}/risk`);
  }

  async getFullRisk(portfolioId: number, forceRefresh = false): Promise<FullRiskMetrics> {
    return apiClient.get<FullRiskMetrics>(`/portfolios/${portfolioId}/risk-full`, {
      params: forceRefresh ? { force_refresh: true } : undefined,
    });
  }
}

export const portfoliosApi = new PortfoliosApi();
