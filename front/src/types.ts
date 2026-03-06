export interface Dividend {
  date: string;
  amount: number;
  yield: number;
}

export interface Coupon {
  date: string;
  amount: number;
  type: string;
  isPaid: boolean;
}

export interface FinancialStatement {
  periodEndDate: string;
  reportType: 'Annual' | 'Quarterly';
  revenue: string;
  netIncome: string;
  ebit: string;
  ocf: string;
}

export interface Position {
  instrumentId: string;
  instrumentName: string;
  quantity: number;
  avgBuyPrice: number;
  currentPrice: number;
  instrumentType: 'Stock' | 'Bond' | 'ETF' | 'Crypto' | 'Derivative';
  isin?: string; // Optional for icon display in positions
}

export interface Issuer {
  id: string;
  name: string; // Short name
  fullName: string;
  ticker: string;
  isin: string; // Added for logo fetching
  sector: string;
  marketCap: string;
  peRatio: number;
  revenue: string;
  trend: number[]; 
  status: 'Active' | 'Delisted' | 'Watchlist';
  fundamentals: {
    roe: number;
    debtToEquity: number;
    pbRatio: number;
  };
  financialStatements: FinancialStatement[];
  availableInstruments: string[]; // IDs of instruments
}

export interface Instrument {
  id: string;
  name: string;
  isin: string;
  figi: string;
  type: 'Stock' | 'Bond' | 'ETF' | 'Crypto' | 'Derivative';
  price: number;
  currency: string;
  change24h: number; 
  volatility: 'Low' | 'Medium' | 'High';
  riskScore: number;
  // Stock Specifics
  dividends?: Dividend[];
  stockFundamentals?: {
    eps: number;
    beta: number;
    dividendYield: number;
  };
  // Bond Specifics
  bondInfo?: {
    nominalValue: number;
    maturityDate: string;
    nkd: number; // Accrued Interest
    duration: number; // Years
    couponCount: number;
    yieldToMaturity: number;
    couponType: 'Fixed' | 'Floating' | 'Zero-Coupon';
  };
  coupons?: Coupon[];
}

export interface Client {
  id: string;
  name: string;
  email: string;
  phone: string;
  assetsUnderManagement: number;
  riskProfile: 'Conservative' | 'Balanced' | 'Aggressive';
  lastActivity: string;
  avatarUrl: string;
  joinedDate: string;
}

export interface Portfolio {
  id: string;
  clientId: string;
  clientName: string;
  name: string;
  totalValue: number;
  dayChange: number;
  allocation: { name: string; value: number }[];
  positions: Position[];
}

export interface Report {
  id: string;
  portfolioId: string;
  portfolioName: string;
  title: string;
  date: string;
  type: 'Performance' | 'Tax' | 'Audit';
  status: 'Ready' | 'Generating';
}

export type View = 'dashboard' | 'issuers' | 'instruments' | 'clients' | 'ai-agent' | 'portfolios' | 'reports' | 'profile';

export interface ChatSession {
  id: string;
  title: string;
  date: string;
  preview: string;
}

export interface AISettings {
  provider: string;
  model: string;
  systemPrompt: string;
  temperature: number;
}