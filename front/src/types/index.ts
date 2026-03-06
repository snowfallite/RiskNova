export type UserRole = 'analyst' | 'admin';

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: UserRole;
  is_active: boolean;
}

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
}

export interface PaginatedResponse<T> {
  data: T[];
  meta: { page: number; total: number; per_page: number };
}

export interface ApiError {
  error: { code: string; message: string; details?: Record<string, unknown> };
}

export interface Issuer {
  id: string;
  full_name: string;
  short_name: string;
  ticker: string;
  isin: string;
  sector: string;
  country: string;
  description: string;
  website: string;
}

export interface Instrument {
  id: string;
  figi: string;
  isin: string;
  name: string;
  ticker: string;
  type: 'equity' | 'bond' | 'etf' | 'fund';
  currency: string;
  last_price: number;
  change_percent: number;
  issuer_id: string;
}

export interface Client {
  id: string;
  first_name: string;
  last_name: string;
  middle_name?: string;
  email: string;
  phone: string;
  birth_date: string;
  risk_profile: 'conservative' | 'moderate' | 'aggressive';
  notes?: string;
}

export interface Portfolio {
  id: string;
  client_id: string;
  name: string;
  description?: string;
  currency: string;
  total_value: number;
  invested_value: number;
  pnl: number;
  pnl_percent: number;
}

export interface PortfolioPosition {
  id: string;
  portfolio_id: string;
  instrument_id: string;
  instrument: Instrument;
  quantity: number;
  avg_buy_price: number;
  current_price: number;
  total_value: number;
  pnl: number;
  pnl_percent: number;
  share_percent: number;
}

export interface Report {
  id: string;
  title: string;
  portfolio_id: string;
  report_type: string;
  period_from: string;
  period_to: string;
  format: 'pdf' | 'xlsx' | 'web';
  status: 'pending' | 'processing' | 'done' | 'error';
  file_path?: string;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
}

export interface SendMessageRequest {
  content: string;
  page_context?: {
    type: 'client' | 'issuer' | 'security';
    object_id: string;
  };
}
