import { apiClient } from './client';
import type { InstrumentSearchResponse, Instrument, Fundamentals, InstrumentPrice, CandlesResponse, LogoResponse, BondDetailsResponse, DividendsResponse } from '../types';

export class InstrumentsApi {
  async listFromDB(skip = 0, limit = 50): Promise<Instrument[]> {
    return apiClient.get<Instrument[]>('/instruments', { params: { skip, limit } });
  }

  async search(query: string, onlyTradeable = true): Promise<InstrumentSearchResponse> {
    return apiClient.get<InstrumentSearchResponse>('/instruments/search', {
      params: { q: query, only_tradeable: onlyTradeable },
    });
  }

  async get(uid: string): Promise<Instrument> {
    return apiClient.get<Instrument>(`/instruments/${uid}`);
  }

  async getFundamentals(uid: string, forceRefresh = false): Promise<Fundamentals> {
    return apiClient.get<Fundamentals>(`/instruments/${uid}/fundamentals`, {
      params: { force_refresh: forceRefresh },
    });
  }

  async getPrice(uid: string, forceRefresh = false): Promise<InstrumentPrice> {
    return apiClient.get<InstrumentPrice>(`/instruments/${uid}/price`, {
      params: { force_refresh: forceRefresh },
    });
  }

  async refresh(uid: string): Promise<void> {
    return apiClient.post(`/instruments/${uid}/refresh`);
  }

  async getBondDetails(uid: string): Promise<BondDetailsResponse> {
    return apiClient.get<BondDetailsResponse>(`/instruments/${uid}/bond-details`);
  }

  async getDividends(uid: string): Promise<DividendsResponse> {
    return apiClient.get<DividendsResponse>(`/instruments/${uid}/dividends`);
  }

  async getLogo(uid: string): Promise<LogoResponse> {
    return apiClient.get<LogoResponse>(`/instruments/${uid}/logo`);
  }

  async getCandles(
    uid: string,
    interval: string = '1d',
    fromDate?: Date,
    toDate?: Date,
  ): Promise<CandlesResponse> {
    return apiClient.get<CandlesResponse>(`/instruments/${uid}/candles`, {
      params: {
        interval,
        ...(fromDate ? { from_date: fromDate.toISOString() } : {}),
        ...(toDate ? { to_date: toDate.toISOString() } : {}),
      },
    });
  }
}

export const instrumentsApi = new InstrumentsApi();
