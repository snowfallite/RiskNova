// ==================== AUTH ====================
export interface LoginRequest {
  login: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

// ==================== USER ====================
export type UserRole = 'admin' | 'analyst';

export interface CurrentUser {
  id: number;
  login: string;
  full_name: string;
  email: string | null;
  role: UserRole;
  is_active: boolean;
  created_date: string;
  last_login: string | null;
}

// ==================== CLIENT ====================
export type RiskProfile = 'conservative' | 'moderate' | 'aggressive';

export interface Client {
  id: number;
  full_name: string;
  email: string | null;
  phone: string | null;
  notes: string | null;
  is_active: boolean;
  created_date: string;
}

export interface ClientCreate {
  full_name: string;
  email?: string | null;
  phone?: string | null;
  notes?: string | null;
}

export interface ClientUpdate {
  full_name?: string;
  email?: string | null;
  phone?: string | null;
  notes?: string | null;
  is_active?: boolean;
}

// ==================== PORTFOLIO ====================
export interface Portfolio {
  id: number;
  client_id: number;
  name: string;
  risk_profile: RiskProfile;
  currency: string;
  description: string | null;
  created_date: string;
  updated_date: string;
}

export interface PortfolioCreate {
  client_id: number;
  name: string;
  risk_profile: RiskProfile;
  currency?: string;
  description?: string | null;
}

export interface PortfolioUpdate {
  name?: string;
  risk_profile?: RiskProfile;
  description?: string | null;
}

export interface Position {
  id: number;
  portfolio_id: number;
  instrument_uid: string;
  quantity: number;
  avg_cost: number;
  last_updated: string;
}

export interface PositionCreate {
  instrument_uid: string;
  quantity: number;
  avg_cost: number;
}

export interface PositionUpdate {
  quantity?: number;
  avg_cost?: number;
}

// ==================== ANALYTICS ====================
export interface PositionAnalytics {
  instrument_uid: string;
  ticker: string;
  name: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  position_value: number;
  pnl: number;
  pnl_percent: number;
  weight: number;
}

export interface PortfolioAnalytics {
  portfolio_id: number;
  total_value: number;
  total_cost: number;
  total_pnl: number;
  total_pnl_percent: number;
  positions: PositionAnalytics[];
  allocation: {
    by_type?: Record<string, number>;
    by_sector?: Record<string, number>;
  };
  cached: boolean;
  calculated_at: string;
}

export interface RiskMetrics {
  portfolio_id: number;
  weighted_beta: number | null;
  sharpe_ratio: number | null;
  sortino_ratio: number | null;
  max_drawdown: number | null;
  cached: boolean;
  calculated_at: string;
}

export interface ConcentrationItem {
  ticker: string;
  name: string;
  weight: number;
  warning: boolean;
}

export interface CorrelationMatrix {
  tickers: string[];
  matrix: number[][];
}

export interface FrontierPoint {
  risk: number;
  ret: number;
  sharpe: number;
}

export interface FullRiskMetrics {
  portfolio_id: number;
  portfolio_beta: number | null;
  var_95: number | null;
  var_99: number | null;
  var_parametric_95: number | null;
  cvar_95: number | null;
  sharpe_ratio: number | null;
  sortino_ratio: number | null;
  max_drawdown: number | null;
  annual_return: number | null;
  annual_volatility: number | null;
  concentration: ConcentrationItem[];
  correlation: CorrelationMatrix | null;
  frontier_points: FrontierPoint[];
  current_point: FrontierPoint | null;
  best_sharpe_point: FrontierPoint | null;
  cached: boolean;
  calculated_at: string;
  data_days: number;
  risk_free_rate: number;
}

// ==================== INSTRUMENTS ====================
export interface InstrumentSearchResult {
  uid: string;
  figi: string;
  ticker: string;
  isin: string;
  name: string;
  instrument_type: string;
  api_trade_available: boolean;
  sector?: string | null;
}

export interface InstrumentSearchResponse {
  items: InstrumentSearchResult[];
  total: number;
  cached: boolean;
}

export interface Instrument {
  id: number;
  uid: string;
  figi: string | null;
  isin: string | null;
  ticker: string | null;
  name: string | null;
  instrument_type: string | null;
  currency: string | null;
  lot_size: number | null;
  sector: string | null;
  created_date: string | null;
}

export interface Fundamentals {
  uid: string;
  asset_uid: string | null;
  currency: string | null;
  market_capitalization: number | null;
  price_to_sales_ttm: number | null;
  dividend_yield_daily_ttm: number | null;
  dividend_rate_ttm: number | null;
  beta: number | null;
  high_price_last_52_weeks: number | null;
  low_price_last_52_weeks: number | null;
  free_float: number | null;
  average_daily_volume_last_10_days: number | null;
  cached: boolean;
  updated_at: string | null;
}

export interface InstrumentPrice {
  uid: string;
  figi: string;
  price: number;
  currency: string;
  change_percent: number | null;
  cached: boolean;
  updated_at: string | null;
}

// ==================== AI ====================
export interface AiSession {
  id: number;
  employee_id: number;
  title: string | null;
  context_type: string | null;
  context_id: number | null;
  created_date: string;
  updated_date: string;
}

export interface AiSessionCreate {
  context_type?: 'portfolio' | 'instrument' | 'general';
  context_id?: number | null;
  title?: string | null;
}

export interface AiMessage {
  id: number;
  session_id: number;
  role: 'user' | 'assistant' | 'system';
  content: string;
  tokens_used: number | null;
  created_date: string;
}

export interface AiConfig {
  id: number;
  provider: 'openai' | 'anthropic' | 'ollama';
  model: string;
  api_key: string | null;
  api_base_url: string | null;
  system_prompt: string;
  temperature: number;
  max_tokens: number;
  is_active: boolean;
  created_date: string;
  updated_date: string;
}

export interface AiConfigUpdate {
  provider?: 'openai' | 'anthropic' | 'ollama';
  model?: string;
  api_key?: string | null;
  api_base_url?: string | null;
  system_prompt?: string;
  temperature?: number;
  max_tokens?: number;
  is_active?: boolean;
}

export interface QuickAnalyzeRequest {
  uid?: string | null;
  portfolio_id?: number | null;
  include_web_search?: boolean;
}

export interface QuickAnalyzeResponse {
  content: string;
  tokens_used: number | null;
}

// ==================== ISSUERS ====================
export interface Issuer {
  id: number;
  name: string;
  sector: string | null;
  country: string | null;
  description: string | null;
  instrument_count: number;
}

export interface IssuerDetail extends Issuer {
  instruments: Instrument[];
}

// ==================== ADMIN ====================
export interface Employee {
  id: number;
  login: string;
  full_name: string;
  email: string | null;
  role: UserRole;
  is_active: boolean;
  created_date: string;
  last_login: string | null;
}

export interface EmployeeCreate {
  login: string;
  full_name: string;
  email?: string | null;
  role: UserRole;
  password: string;
  is_active?: boolean;
}

export interface EmployeeUpdate {
  full_name?: string;
  email?: string | null;
  role?: UserRole;
  is_active?: boolean;
  password?: string;
}

export interface SystemSetting {
  id: number;
  setting_key: string;
  setting_value: string;
  description: string | null;
  updated_date: string;
}

// ==================== CANDLES ====================
export interface CandleItem {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  is_complete: boolean;
}

export interface CandlesResponse {
  uid: string;
  interval: string;
  candles: CandleItem[];
}

export interface LogoResponse {
  uid: string;
  url: string | null;
}

// ==================== BOND DETAILS ====================
export interface CouponItem {
  coupon_number: number;
  coupon_date: string;
  pay_one_bond: number;
  coupon_type: string;
  is_paid: boolean;
}

export interface BondDetailsResponse {
  uid: string;
  nominal: number;
  aci: number;
  aci_percent: number;
  amortization: boolean;
  coupon_qty_per_year: number;
  coupon_rate: number;
  pay_one_bond: number;
  current_yield: number | null;
  simple_ytm: number | null;
  maturity_date: string | null;
  coupon_type: string;
  floating_coupon: boolean;
  paid_coupons_count: number;
  total_coupons: number;
  coupons: CouponItem[];
  cached: boolean;
}

// ==================== DIVIDENDS ====================
export interface DividendItem {
  record_date: string | null;
  payment_date: string | null;
  declared_date: string | null;
  last_buy_date: string | null;
  dividend_net: number;
  yield_value: number;
}

export interface DividendsResponse {
  uid: string;
  dividends: DividendItem[];
  cached: boolean;
}

// ==================== DISCLOSURE ====================
export interface DisclosureCompany {
  id: number;
  inn: string;
  name: string;
  company_id: number | null;
  crawled_at: string | null;
  created_date: string;
}

export interface DisclosureDocument {
  id: number;
  inn: string;
  doc_type: number;
  year: number;
  title: string;
  url?: string | null;
  crawled_at: string;
  text_content?: string | null;
}

export interface DisclosureFinancial {
  id: number;
  inn: string;
  year: number;
  metric: string;
  value: number | null;
  source: string | null;
}

export interface CrawlRequest {
  query: string;
  doc_types?: number[];
  years?: number[] | null;
}

export interface CrawlResult {
  company: string;
  inn: string;
  company_id: number;
  documents_found: number;
  metrics_extracted: number;
  warning?: string | null;
}

export interface SearchCandidate {
  company_id: number;
  name: string;
  inn: string;
}

export interface CrawlEvent {
  type: 'status' | 'progress' | 'done' | 'error';
  step?: string;
  message: string;
  current?: number;
  total?: number;
  company?: string;
  inn?: string;
  company_id?: number;
  documents_found?: number;
  warning?: string;
}

// ==================== COMMON ====================
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ApiError {
  detail: string;
}
