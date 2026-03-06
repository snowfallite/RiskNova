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
  isLoading: boolean;
  login: (token: string) => Promise<void>;
  logout: () => void;
  initialize: () => Promise<void>;
}

export interface PaginatedResponse<T> {
  data: T[];
  meta: { page: number; total: number; per_page: number };
}

export interface SingleResponse<T> {
  data: T;
}

export interface ApiError {
  error: { code: string; message: string; details?: Record<string, unknown> };
}

export interface Issuer {
  id: string;
  full_name: string;
  short_name: string;
  ticker: string | null;
  isin: string | null;
  sector_id: number | null;
  sector_name: string | null;
  country: string;
  description: string | null;
  website: string | null;
  instrument_count: number;
  created_at: string;
  updated_at: string;
}

export interface Instrument {
  id: string;
  issuer_id: string | null;
  type_id: number;
  type_name: string | null;
  figi: string | null;
  isin: string | null;
  tinvest_uid: string | null;
  name: string;
  currency: string;
  lot_size: number;
  exchange: string | null;
  class_code: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Client {
  id: string;
  first_name: string;
  last_name: string;
  middle_name?: string;
  email: string | null;
  phone: string | null;
  birth_date: string | null;
  risk_profile_id: number | null;
  risk_profile_name: string | null;
  notes?: string;
  portfolio_count: number;
  created_at: string;
  updated_at: string;
}

export interface Portfolio {
  id: string;
  client_id: string;
  name: string;
  description?: string;
  currency: string;
  risk_profile_id: number | null;
  position_count: number;
  created_at: string;
  updated_at: string;
}

export interface PortfolioPosition {
  id: string;
  portfolio_id: string;
  instrument_id: string;
  instrument_name: string | null;
  instrument_ticker: string | null;
  instrument_figi: string | null;
  quantity: number;
  avg_buy_price: number;
  currency: string;
  opened_at: string;
  updated_at: string;
}

export interface Report {
  id: string;
  title: string;
  portfolio_id: string;
  created_by: string | null;
  report_type: string;
  period_from: string;
  period_to: string;
  format: 'pdf' | 'xlsx' | 'web';
  status: 'pending' | 'processing' | 'done' | 'error';
  error_message: string | null;
  file_path: string | null;
  total_value: number | null;
  total_income: number | null;
  income_percent: number | null;
  created_at: string;
}

export interface Chat {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  model?: string;
  tokens_used?: number;
  created_at: string;
}

export interface SendMessageRequest {
  content: string;
  page_context?: {
    type: 'client' | 'issuer' | 'security';
    object_id: string;
  };
}

export interface PlatformSettings {
  tinvest_use_sandbox: boolean;
  tinvest_token_set: boolean;
}

export interface AISettings {
  ai_provider: string;
  ai_model: string;
  ai_api_key_set: boolean;
  ai_base_url: string;
  ai_system_prompt: string;
  ai_temperature: number;
  ai_max_tokens: number;
  ai_context_messages: number;
  tavily_api_key_set: boolean;
  web_search_enabled: boolean;
  web_search_max_results: number;
}
