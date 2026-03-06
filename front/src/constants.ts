import { Issuer, Instrument, Client, Portfolio, Report, ChatSession } from './types';

export const ISSUERS: Issuer[] = [
  { 
    id: '1', 
    name: 'Sberbank', 
    fullName: 'PJSC Sberbank',
    ticker: 'SBER', 
    isin: 'RU0009029540',
    sector: 'Financial', 
    marketCap: '6.8T ₽', 
    peRatio: 5.2, 
    revenue: '3.1T ₽', 
    trend: [250, 255, 260, 258, 272], 
    status: 'Active',
    fundamentals: { roe: 24.5, debtToEquity: 0.8, pbRatio: 1.1 },
    financialStatements: [
      { periodEndDate: '2023-12-31', reportType: 'Annual', revenue: '3.1T', netIncome: '1.5T', ebit: '1.9T', ocf: '1.2T' },
      { periodEndDate: '2024-03-31', reportType: 'Quarterly', revenue: '900B', netIncome: '390B', ebit: '500B', ocf: '300B' }
    ],
    availableInstruments: ['5'] 
  },
  { 
    id: '2', 
    name: 'Gazprom', 
    fullName: 'PJSC Gazprom',
    ticker: 'GAZP', 
    isin: 'RU0007661625',
    sector: 'Energy', 
    marketCap: '3.9T ₽', 
    peRatio: 3.8, 
    revenue: '8.5T ₽', 
    trend: [160, 158, 155, 152, 150], 
    status: 'Active',
    fundamentals: { roe: 8.5, debtToEquity: 0.4, pbRatio: 0.3 },
    financialStatements: [],
    availableInstruments: []
  },
  { 
    id: '3', 
    name: 'Lukoil', 
    fullName: 'PJSC Lukoil',
    ticker: 'LKOH', 
    isin: 'RU0009024277',
    sector: 'Energy', 
    marketCap: '5.1T ₽', 
    peRatio: 4.8, 
    revenue: '2.8T ₽', 
    trend: [7200, 7300, 7450, 7500, 7600], 
    status: 'Active',
    fundamentals: { roe: 18.2, debtToEquity: 0.1, pbRatio: 0.9 },
    financialStatements: [],
    availableInstruments: []
  },
];

export const INSTRUMENTS: Instrument[] = [
  { 
    id: '1', 
    name: 'OFZ 26238', 
    isin: 'RU000A1038V6',
    figi: 'BBG000000001',
    type: 'Bond', 
    price: 68.50, 
    currency: 'RUB', 
    change24h: 0.15, 
    volatility: 'Low', 
    riskScore: 1,
    bondInfo: {
      nominalValue: 1000,
      maturityDate: '2041-05-15',
      nkd: 12.45,
      duration: 10.2,
      couponCount: 34,
      yieldToMaturity: 13.5,
      couponType: 'Fixed'
    },
    coupons: [
      { date: '2024-06-15', amount: 35.40, type: 'Fixed', isPaid: false },
      { date: '2024-12-15', amount: 35.40, type: 'Fixed', isPaid: false },
    ]
  },
  { 
    id: '2', 
    name: 'Tinkoff iMOEX', 
    isin: 'RU000A101X76',
    figi: 'BBG000TMOS01',
    type: 'ETF', 
    price: 6.85, 
    currency: 'RUB', 
    change24h: 1.2, 
    volatility: 'Medium', 
    riskScore: 5 
  },
  { 
    id: '3', 
    name: 'Yandex', 
    isin: 'RU000A0JVW48', 
    figi: 'BBG000YDEX01',
    type: 'Stock', 
    price: 3850.00, 
    currency: 'RUB', 
    change24h: 2.1, 
    volatility: 'High', 
    riskScore: 7 
  },
  { 
    id: '5', 
    name: 'Sberbank', 
    isin: 'RU0009029540',
    figi: 'BBG000SBER01',
    type: 'Stock', 
    price: 272.30, 
    currency: 'RUB', 
    change24h: 1.5, 
    volatility: 'Medium', 
    riskScore: 4,
    stockFundamentals: { eps: 65.43, beta: 1.1, dividendYield: 12.5 },
    dividends: [
      { date: '2024-05-10', amount: 33.4, yield: 12.2 },
      { date: '2023-05-08', amount: 25.0, yield: 10.5 },
    ]
  },
];

export const CLIENTS: Client[] = [
  { id: '1', name: 'Alexander V.', email: 'alex.v@example.com', phone: '+7 (999) 123-45-67', assetsUnderManagement: 15000000, riskProfile: 'Aggressive', lastActivity: '2 mins ago', avatarUrl: 'https://picsum.photos/100/100?random=1', joinedDate: '2021-03-15' },
  { id: '2', name: 'Maria K.', email: 'm.k@tech.ru', phone: '+7 (999) 987-65-43', assetsUnderManagement: 5500000, riskProfile: 'Balanced', lastActivity: '4 hours ago', avatarUrl: 'https://picsum.photos/100/100?random=2', joinedDate: '2022-08-10' },
];

export const PORTFOLIOS: Portfolio[] = [
  { 
    id: '1', 
    clientId: '1', 
    clientName: 'Alexander V.', 
    name: 'Ru Growth', 
    totalValue: 8500000, 
    dayChange: 2.5, 
    allocation: [{ name: 'Stocks', value: 70 }, { name: 'Bonds', value: 20 }, { name: 'Cash', value: 10 }],
    positions: [
      { instrumentId: '5', instrumentName: 'Sberbank', quantity: 2000, avgBuyPrice: 240.50, currentPrice: 272.30, instrumentType: 'Stock', isin: 'RU0009029540' },
      { instrumentId: '3', instrumentName: 'Yandex', quantity: 50, avgBuyPrice: 3500.00, currentPrice: 3850.00, instrumentType: 'Stock', isin: 'RU000A0JVW48' }
    ]
  },
  { 
    id: '2', 
    clientId: '1', 
    clientName: 'Alexander V.', 
    name: 'Ru Bonds', 
    totalValue: 6500000, 
    dayChange: 0.1, 
    allocation: [{ name: 'Bonds', value: 90 }, { name: 'Cash', value: 10 }],
    positions: [
      { instrumentId: '1', instrumentName: 'OFZ 26238', quantity: 5000, avgBuyPrice: 70.00, currentPrice: 68.50, instrumentType: 'Bond', isin: 'RU000A1038V6' }
    ]
  },
];

export const REPORTS: Report[] = [
  { id: '1', portfolioId: '1', portfolioName: 'Ru Growth', title: 'Q3 2023 Performance', date: '2023-10-15', type: 'Performance', status: 'Ready' },
  { id: '2', portfolioId: '1', portfolioName: 'Ru Growth', title: 'Annual Tax Statement', date: '2023-11-01', type: 'Tax', status: 'Ready' },
  { id: '3', portfolioId: '2', portfolioName: 'Ru Bonds', title: 'Rebalancing Audit', date: '2023-12-05', type: 'Audit', status: 'Generating' },
];

export const CHAT_HISTORY: ChatSession[] = [
  { id: '1', title: 'Analysis: Sberbank Dividends', date: 'Today', preview: 'The projected dividend yield...' },
  { id: '2', title: 'OFZ Yield Curve', date: 'Yesterday', preview: 'RGBI index is showing...' },
  { id: '3', title: 'Issuer: Gazprom Risks', date: 'Oct 24', preview: 'Analyzing the export revenue...' },
];

export const ALERTS = [
  { id: 1, type: 'Agent', message: 'Ru Growth portfolio has exceeded 5% volatility threshold.' },
  { id: 2, type: 'System', message: 'Q3 Report for Ru Bonds is ready for download.' },
  { id: 3, type: 'Agent', message: 'Sberbank earnings report released. Positive surprise.' },
];