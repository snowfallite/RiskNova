import MockAdapter from 'axios-mock-adapter';
import { apiClient } from '../client';
import { User, PaginatedResponse, Instrument, Issuer, Client, Portfolio, Report } from '../../types';

export const setupMocks = () => {
  const mock = new MockAdapter(apiClient, { delayResponse: 500 });

  // Auth
  mock.onPost('/auth/login').reply(200, {
    access_token: 'mock_jwt_token',
    user: {
      id: 'u1',
      email: 'admin@lumina.finance',
      first_name: 'Admin',
      last_name: 'User',
      role: 'admin',
      is_active: true,
    } as User,
  });

  mock.onPost('/auth/logout').reply(200);

  // Dashboard Summary
  mock.onGet('/portfolios/summary').reply(200, {
    total_value: 14250592,
  });

  mock.onGet('/market/status').reply(200, {
    status: 'online',
  });

  // Instruments
  const mockInstruments: Instrument[] = [
    { id: 'i1', figi: 'BBG004730N88', isin: 'RU0009024277', name: 'LUKOIL', ticker: 'LKOH', type: 'equity', currency: 'RUB', last_price: 7250, change_percent: 1.5, issuer_id: 'is1' },
    { id: 'i2', figi: 'BBG004S681W1', isin: 'RU0009029540', name: 'Sberbank', ticker: 'SBER', type: 'equity', currency: 'RUB', last_price: 285.5, change_percent: 0.8, issuer_id: 'is2' },
    { id: 'i3', figi: 'BBG004730ZJ9', isin: 'RU0009029557', name: 'Sberbank Pref', ticker: 'SBERP', type: 'equity', currency: 'RUB', last_price: 284.0, change_percent: 0.9, issuer_id: 'is2' },
    { id: 'i4', figi: 'BBG004731489', isin: 'RU0009028609', name: 'Norilsk Nickel', ticker: 'GMKN', type: 'equity', currency: 'RUB', last_price: 16400, change_percent: -0.5, issuer_id: 'is3' },
    { id: 'i5', figi: 'BBG0047315Y7', isin: 'RU0009029524', name: 'Surgutneftegas', ticker: 'SNGS', type: 'equity', currency: 'RUB', last_price: 29.5, change_percent: 2.1, issuer_id: 'is4' },
  ];

  mock.onGet('/instruments').reply((config) => {
    return [200, {
      data: mockInstruments,
      meta: { page: 1, total: mockInstruments.length, per_page: 20 }
    } as PaginatedResponse<Instrument>];
  });

  mock.onPost('/instruments/search').reply((config) => {
    return [200, mockInstruments];
  });

  // Clients
  const mockClients: Client[] = [
    { id: 'c1', first_name: 'Ivan', last_name: 'Ivanov', email: 'ivan@example.com', phone: '+79991234567', birth_date: '1980-01-01', risk_profile: 'moderate' },
    { id: 'c2', first_name: 'Petr', last_name: 'Petrov', email: 'petr@example.com', phone: '+79997654321', birth_date: '1990-05-15', risk_profile: 'aggressive' },
  ];

  mock.onGet('/clients').reply((config) => {
    return [200, {
      data: mockClients,
      meta: { page: 1, total: mockClients.length, per_page: 20 }
    } as PaginatedResponse<Client>];
  });

  // Issuers
  const mockIssuers: Issuer[] = [
    { id: 'is1', full_name: 'PJSC LUKOIL', short_name: 'LUKOIL', ticker: 'LKOH', isin: 'RU0009024277', sector: 'Energy', country: 'Russia', description: 'Oil and gas company', website: 'lukoil.ru' },
    { id: 'is2', full_name: 'Sberbank of Russia', short_name: 'Sberbank', ticker: 'SBER', isin: 'RU0009029540', sector: 'Financials', country: 'Russia', description: 'Banking and financial services', website: 'sberbank.ru' },
  ];

  mock.onGet('/issuers').reply((config) => {
    return [200, {
      data: mockIssuers,
      meta: { page: 1, total: mockIssuers.length, per_page: 20 }
    } as PaginatedResponse<Issuer>];
  });

  // Portfolios
  const mockPortfolios: Portfolio[] = [
    { id: 'p1', client_id: 'c1', name: 'Main Portfolio', currency: 'RUB', total_value: 1000000, invested_value: 900000, pnl: 100000, pnl_percent: 11.1 },
    { id: 'p2', client_id: 'c2', name: 'Aggressive Growth', currency: 'RUB', total_value: 500000, invested_value: 450000, pnl: 50000, pnl_percent: 11.1 },
  ];

  mock.onGet('/portfolios').reply((config) => {
    return [200, {
      data: mockPortfolios,
      meta: { page: 1, total: mockPortfolios.length, per_page: 20 }
    } as PaginatedResponse<Portfolio>];
  });

  // Reports
  const mockReports: Report[] = [
    { id: 'r1', title: 'Q1 Summary', portfolio_id: 'p1', report_type: 'summary', period_from: '2023-01-01', period_to: '2023-03-31', format: 'pdf', status: 'done', created_at: '2023-04-01T10:00:00Z' },
    { id: 'r2', title: 'Monthly Detail', portfolio_id: 'p2', report_type: 'detailed', period_from: '2023-04-01', period_to: '2023-04-30', format: 'xlsx', status: 'processing', created_at: '2023-05-01T10:00:00Z' },
  ];

  mock.onGet('/reports').reply((config) => {
    return [200, {
      data: mockReports,
      meta: { page: 1, total: mockReports.length, per_page: 20 }
    } as PaginatedResponse<Report>];
  });

  // AI Chats
  mock.onGet('/ai/chats').reply(200, [
    { id: 'chat1', title: 'Market Analysis', date: '2023-10-27', preview: 'What is the current trend...' }
  ]);
  
  mock.onPost('/ai/chats').reply(200, { id: 'chat2', title: 'New Chat', date: 'Just now', preview: '...' });

  console.log('API Mocks initialized');
};
