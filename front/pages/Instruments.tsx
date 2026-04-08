import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { createChart, ColorType } from 'lightweight-charts';
import type { IChartApi } from 'lightweight-charts';
import {
  Search, Bot, RefreshCw, ChevronDown, ChevronUp,
  Star, Clock, X, BarChart3, TrendingUp,
} from 'lucide-react';
import { GlassCard } from '../components/GlassCard';
import { TypeBadge } from '../components/ui/Badge';
import { Spinner } from '../components/ui/Spinner';
import { instrumentsApi } from '../api/instruments.api';
import { aiApi } from '../api/ai.api';
import { formatRub, formatPercent, formatDateTime, formatDate } from '../utils/formatters';
import type { InstrumentSearchResult, CandleItem, BondDetailsResponse, DividendsResponse } from '../types';

// ── localStorage helpers ──────────────────────────────────────
const RECENT_KEY = 'rn:recentSearches';
const FAV_KEY = 'rn:favorites';
const MAX_RECENT = 8;

const getRecent = (): string[] => {
  try { return JSON.parse(localStorage.getItem(RECENT_KEY) ?? '[]'); } catch { return []; }
};
const saveRecent = (q: string): string[] => {
  const next = [q, ...getRecent().filter(r => r !== q)].slice(0, MAX_RECENT);
  localStorage.setItem(RECENT_KEY, JSON.stringify(next));
  return next;
};
const removeRecent = (q: string): string[] => {
  const next = getRecent().filter(r => r !== q);
  localStorage.setItem(RECENT_KEY, JSON.stringify(next));
  return next;
};

const getFavorites = (): InstrumentSearchResult[] => {
  try { return JSON.parse(localStorage.getItem(FAV_KEY) ?? '[]'); } catch { return []; }
};
const toggleFav = (instr: InstrumentSearchResult): InstrumentSearchResult[] => {
  const favs = getFavorites();
  const exists = favs.some(f => f.uid === instr.uid);
  const next = exists ? favs.filter(f => f.uid !== instr.uid) : [instr, ...favs];
  localStorage.setItem(FAV_KEY, JSON.stringify(next));
  return next;
};
const isFav = (uid: string) => getFavorites().some(f => f.uid === uid);

// ── Static top-by-sector data ─────────────────────────────────
const SECTOR_TOP: { sector: string; tickers: { ticker: string; name: string }[] }[] = [
  {
    sector: 'Нефть и газ',
    tickers: [
      { ticker: 'ROSN', name: 'Роснефть' },
      { ticker: 'LKOH', name: 'Лукойл' },
      { ticker: 'GAZP', name: 'Газпром' },
      { ticker: 'NVTK', name: 'Новатэк' },
      { ticker: 'TATN', name: 'Татнефть' },
    ],
  },
  {
    sector: 'Финансы',
    tickers: [
      { ticker: 'SBER', name: 'Сбербанк' },
      { ticker: 'VTBR', name: 'ВТБ' },
      { ticker: 'MOEX', name: 'МосБиржа' },
      { ticker: 'BSPB', name: 'Банк СПб' },
      { ticker: 'SFIN', name: 'СФИ' },
    ],
  },
  {
    sector: 'IT / Технологии',
    tickers: [
      { ticker: 'YNDX', name: 'Яндекс' },
      { ticker: 'OZON', name: 'Ozon' },
      { ticker: 'POSI', name: 'Positive Tech' },
      { ticker: 'ASTR', name: 'Астра' },
      { ticker: 'VK', name: 'VK' },
    ],
  },
  {
    sector: 'Металлы и добыча',
    tickers: [
      { ticker: 'GMKN', name: 'Норникель' },
      { ticker: 'NLMK', name: 'НЛМК' },
      { ticker: 'CHMF', name: 'Северсталь' },
      { ticker: 'MAGN', name: 'ММК' },
      { ticker: 'ALRS', name: 'АЛРОСА' },
    ],
  },
  {
    sector: 'Ритейл',
    tickers: [
      { ticker: 'MGNT', name: 'Магнит' },
      { ticker: 'X5', name: 'Х5 Ретейл' },
      { ticker: 'FIXP', name: 'Fix Price' },
      { ticker: 'LENT', name: 'Лента' },
    ],
  },
  {
    sector: 'Телеком',
    tickers: [
      { ticker: 'MTSS', name: 'МТС' },
      { ticker: 'RTKM', name: 'Ростелеком' },
      { ticker: 'VKCO', name: 'VK' },
    ],
  },
];

// ── CandleChart ───────────────────────────────────────────────
type ChartInterval = '1h' | '1d' | '1w';
type ChartType = 'candle' | 'line';

const CandleChart: React.FC<{ uid: string }> = ({ uid }) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [interval, setInterval] = useState<ChartInterval>('1d');
  const [chartType, setChartType] = useState<ChartType>('candle');

  const { data, isLoading, isError } = useQuery({
    queryKey: ['candles', uid, interval],
    queryFn: () => instrumentsApi.getCandles(uid, interval),
    staleTime: 300_000,
  });

  // Build/rebuild chart when data or type changes
  useEffect(() => {
    if (!containerRef.current || !data?.candles.length) return;

    // Destroy previous instance
    if (chartRef.current) {
      chartRef.current.remove();
      chartRef.current = null;
    }

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#666',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: 'rgba(0,0,0,0.06)' },
        horzLines: { color: 'rgba(0,0,0,0.06)' },
      },
      rightPriceScale: { borderColor: 'rgba(0,0,0,0.08)' },
      timeScale: {
        borderColor: 'rgba(0,0,0,0.08)',
        timeVisible: interval === '1h',
        secondsVisible: false,
      },
      width: containerRef.current.clientWidth,
      height: 280,
      crosshair: { mode: 1 },
      handleScroll: true,
      handleScale: true,
    });
    chartRef.current = chart;

    const sorted = [...data.candles].sort(
      (a, b) => new Date(a.time).getTime() - new Date(b.time).getTime()
    );

    if (chartType === 'candle') {
      const series = chart.addCandlestickSeries({
        upColor: '#34C759',
        downColor: '#FF3B30',
        borderUpColor: '#34C759',
        borderDownColor: '#FF3B30',
        wickUpColor: '#34C759',
        wickDownColor: '#FF3B30',
      });
      series.setData(
        sorted.map((c: CandleItem) => ({
          time: (new Date(c.time).getTime() / 1000) as any,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        }))
      );
    } else {
      const series = chart.addAreaSeries({
        lineColor: '#007AFF',
        topColor: 'rgba(0,122,255,0.15)',
        bottomColor: 'rgba(0,122,255,0.0)',
        lineWidth: 2,
      });
      series.setData(
        sorted.map((c: CandleItem) => ({
          time: (new Date(c.time).getTime() / 1000) as any,
          value: c.close,
        }))
      );
    }

    chart.timeScale().fitContent();

    const obs = new ResizeObserver(() => {
      if (chartRef.current && containerRef.current) {
        chartRef.current.applyOptions({ width: containerRef.current.clientWidth });
      }
    });
    obs.observe(containerRef.current);

    return () => {
      obs.disconnect();
      if (chartRef.current) {
        chartRef.current.remove();
        chartRef.current = null;
      }
    };
  }, [data, chartType, interval]);

  return (
    <div className="mt-4">
      {/* Controls */}
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-semibold text-[#1A1A1A]">График</p>
        <div className="flex gap-2">
          {/* Chart type */}
          <div className="flex bg-white/50 rounded-[10px] p-0.5 gap-0.5">
            {(['candle', 'line'] as ChartType[]).map(t => (
              <button
                key={t}
                onClick={() => setChartType(t)}
                className={`px-3 py-1 rounded-[8px] text-xs font-medium transition-colors ${
                  chartType === t ? 'bg-white shadow-sm text-[#007AFF]' : 'text-[#666] hover:text-[#1A1A1A]'
                }`}
              >
                {t === 'candle' ? 'Свечи' : 'Линия'}
              </button>
            ))}
          </div>
          {/* Interval */}
          <div className="flex bg-white/50 rounded-[10px] p-0.5 gap-0.5">
            {(['1h', '1d', '1w'] as ChartInterval[]).map(i => (
              <button
                key={i}
                onClick={() => setInterval(i)}
                className={`px-3 py-1 rounded-[8px] text-xs font-medium transition-colors ${
                  interval === i ? 'bg-white shadow-sm text-[#007AFF]' : 'text-[#666] hover:text-[#1A1A1A]'
                }`}
              >
                {i === '1h' ? '1ч' : i === '1d' ? '1д' : '1н'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="flex justify-center items-center h-[280px]"><Spinner size="md" /></div>
      ) : isError || !data?.candles.length ? (
        <div className="flex justify-center items-center h-[280px] text-sm text-[#999]">
          Нет данных для отображения
        </div>
      ) : (
        <div
          ref={containerRef}
          className="w-full rounded-[12px] overflow-hidden bg-white/20"
          style={{ height: 280 }}
        />
      )}
    </div>
  );
};

// ── Fundamentals row ──────────────────────────────────────────
const FRow: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
  <div className="flex justify-between items-center py-2 border-b border-white/20 last:border-0">
    <span className="text-sm text-[#666] select-text">{label}</span>
    <span className="text-sm font-medium text-[#1A1A1A] select-text">{value}</span>
  </div>
);

// ── Bond details component ────────────────────────────────────
const BondDetails: React.FC<{ uid: string }> = ({ uid }) => {
  const [showAll, setShowAll] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ['bond-details', uid],
    queryFn: () => instrumentsApi.getBondDetails(uid),
    staleTime: 3_600_000,
  });

  if (isLoading) return <div className="flex justify-center py-4"><Spinner size="sm" /></div>;
  if (!data) return null;

  const paidCoupons = data.coupons.filter(c => c.is_paid);
  const upcomingCoupons = data.coupons.filter(c => !c.is_paid);
  const nextCoupon = upcomingCoupons[0];
  const visibleCoupons = [...(showAll ? paidCoupons : paidCoupons.slice(-3)), ...upcomingCoupons];

  return (
    <div className="space-y-3">
      {/* Parameters */}
      <p className="text-sm font-semibold text-[#1A1A1A]">Параметры облигации</p>
      <div className="bg-white/40 rounded-[14px] px-4 py-2">
        <FRow label="Номинал" value={formatRub(data.nominal)} />
        <FRow label="НКД" value={`${formatRub(data.aci)} (${data.aci_percent.toFixed(3)}%)`} />
        <FRow label="Ставка купона" value={
          <span className="font-semibold text-[#007AFF]">{data.coupon_rate.toFixed(2)}% год.</span>
        } />
        <FRow label="Купон / выплата" value={formatRub(data.pay_one_bond)} />
        <FRow label="Периодичность" value={`${data.coupon_qty_per_year}× в год`} />
        <FRow label="Тип купона" value={data.coupon_type} />
        <FRow label="Амортизация" value={data.amortization ? 'Да' : 'Нет'} />
        {data.maturity_date && (
          <FRow label="Дата погашения" value={formatDate(data.maturity_date)} />
        )}
        {data.current_yield != null && (
          <FRow label="Текушая доходность" value={
            <span className="font-semibold text-[#34C759]">{data.current_yield.toFixed(2)}%</span>
          } />
        )}
        {data.simple_ytm != null && (
          <FRow label="Доходность к погашению" value={
            <span className="font-semibold text-[#34C759]">{data.simple_ytm.toFixed(2)}%</span>
          } />
        )}
      </div>

      {/* Coupon schedule */}
      {data.coupons.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-2">
            <p className="text-sm font-semibold text-[#1A1A1A]">
              Купоны
              <span className="text-xs font-normal text-[#999] ml-2">
                {data.paid_coupons_count} выплачено · {data.total_coupons - data.paid_coupons_count} осталось
              </span>
            </p>
            {paidCoupons.length > 3 && (
              <button
                onClick={() => setShowAll(p => !p)}
                className="text-xs text-[#007AFF] hover:underline"
              >
                {showAll ? 'Скрыть выплаченные' : `Все выплаченные (${paidCoupons.length})`}
              </button>
            )}
          </div>
          <div className="bg-white/40 rounded-[14px] overflow-hidden">
            <div className="max-h-56 overflow-y-auto">
              <table className="w-full text-xs">
                <thead className="sticky top-0 z-10 bg-[#eef4ff]">
                  <tr>
                    <th className="px-3 py-2 text-left font-semibold text-[#666]">№</th>
                    <th className="px-3 py-2 text-left font-semibold text-[#666]">Дата</th>
                    <th className="px-3 py-2 text-right font-semibold text-[#666]">Сумма</th>
                    <th className="px-3 py-2 text-center font-semibold text-[#666]">Статус</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleCoupons.map(c => {
                    const isNext = c.coupon_number === nextCoupon?.coupon_number;
                    return (
                      <tr
                        key={c.coupon_number}
                        className={`border-t border-white/20 ${
                          c.is_paid ? 'opacity-40' : isNext ? 'bg-[#34C759]/8' : ''
                        }`}
                      >
                        <td className="px-3 py-1.5 text-[#888] select-text">{c.coupon_number}</td>
                        <td className="px-3 py-1.5 select-text">{formatDate(c.coupon_date)}</td>
                        <td className="px-3 py-1.5 text-right font-medium select-text">{formatRub(c.pay_one_bond)}</td>
                        <td className="px-3 py-1.5 text-center">
                          {c.is_paid ? (
                            <span className="text-[#34C759] text-sm">Выплачено</span>
                          ) : isNext ? (
                            <span className="inline-block px-1.5 py-0.5 bg-[#007AFF]/15 text-[#007AFF] rounded-[6px] font-semibold">
                              Следующий
                            </span>
                          ) : null}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

// ── Share dividends component ─────────────────────────────────
const ShareDividends: React.FC<{ uid: string }> = ({ uid }) => {
  const { data, isLoading } = useQuery({
    queryKey: ['dividends', uid],
    queryFn: () => instrumentsApi.getDividends(uid),
    staleTime: 21_600_000,
  });

  if (isLoading) return <div className="flex justify-center py-4"><Spinner size="sm" /></div>;

  return (
    <div>
      <p className="text-sm font-semibold text-[#1A1A1A] mb-2">
        Дивиденды
        <span className="text-xs font-normal text-[#999] ml-2">за 10 лет</span>
      </p>
      {!data?.dividends.length ? (
        <p className="text-sm text-[#999] py-3 text-center bg-white/30 rounded-[14px]">
          Выплат за последние 10 лет не найдено
        </p>
      ) : (
        <div className="bg-white/40 rounded-[14px] overflow-hidden">
          <div className="max-h-56 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-[#eef4ff]">
                <tr>
                  <th className="px-3 py-2 text-left font-semibold text-[#666]">Выплата</th>
                  <th className="px-3 py-2 text-right font-semibold text-[#666]">Дивиденд</th>
                  <th className="px-3 py-2 text-right font-semibold text-[#666]">Доходность</th>
                  <th className="px-3 py-2 text-left font-semibold text-[#666]">Последний день покупки</th>
                </tr>
              </thead>
              <tbody>
                {data.dividends.map((d, i) => (
                  <tr key={i} className="border-t border-white/20 hover:bg-white/20">
                    <td className="px-3 py-1.5 select-text">{formatDate(d.payment_date)}</td>
                    <td className="px-3 py-1.5 text-right font-semibold text-[#1A1A1A] select-text">
                      {formatRub(d.dividend_net)}
                    </td>
                    <td className="px-3 py-1.5 text-right font-semibold text-[#34C759] select-text">
                      {d.yield_value.toFixed(2)}%
                    </td>
                    <td className="px-3 py-1.5 text-[#888] select-text">{formatDate(d.last_buy_date)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

// ── Instrument card ───────────────────────────────────────────
const InstrumentCard: React.FC<{
  instrument: InstrumentSearchResult;
  onFavChange?: () => void;
}> = ({ instrument, onFavChange }) => {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [expanded, setExpanded] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [favored, setFavored] = useState(() => isFav(instrument.uid));
  const [refreshing, setRefreshing] = useState(false);
  const [logoError, setLogoError] = useState(false);

  const { data: logoData } = useQuery({
    queryKey: ['logo', instrument.uid],
    queryFn: () => instrumentsApi.getLogo(instrument.uid),
    staleTime: 86_400_000, // 24 h
  });

  const { data: price, isLoading: priceLoading } = useQuery({
    queryKey: ['price', instrument.uid],
    queryFn: () => instrumentsApi.getPrice(instrument.uid),
    enabled: expanded,
    staleTime: 300_000,
  });

  const { data: fund, isLoading: fundLoading } = useQuery({
    queryKey: ['fundamentals', instrument.uid],
    queryFn: () => instrumentsApi.getFundamentals(instrument.uid),
    enabled: expanded,
    staleTime: 600_000,
  });

  const hasFundamentals = fund && (
    fund.market_capitalization != null || fund.price_to_sales_ttm != null ||
    fund.dividend_yield_daily_ttm != null || fund.dividend_rate_ttm != null ||
    fund.beta != null || fund.free_float != null ||
    fund.high_price_last_52_weeks != null || fund.low_price_last_52_weeks != null ||
    fund.average_daily_volume_last_10_days != null
  );

  const handleFav = (e: React.MouseEvent) => {
    e.stopPropagation();
    const next = toggleFav(instrument);
    setFavored(next.some(f => f.uid === instrument.uid));
    onFavChange?.();
  };

  const handleRefresh = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setRefreshing(true);
    try {
      await instrumentsApi.refresh(instrument.uid);
      qc.invalidateQueries({ queryKey: ['price', instrument.uid] });
      qc.invalidateQueries({ queryKey: ['fundamentals', instrument.uid] });
      qc.removeQueries({ queryKey: ['candles', instrument.uid] });
      qc.removeQueries({ queryKey: ['bond-details', instrument.uid] });
      qc.removeQueries({ queryKey: ['dividends', instrument.uid] });
    } finally {
      setRefreshing(false);
    }
  };

  const runAi = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setAiLoading(true);
    try {
      const session = await aiApi.createSession({
        context_type: 'instrument',
        title: `Анализ: ${instrument.ticker || instrument.name}`,
      });
      const msg = `Проведи анализ инструмента ${instrument.ticker} (${instrument.name}): оцени фундаментальные показатели, технический анализ, перспективы и новости.`;
      navigate(`/ai?session=${session.id}&q=${encodeURIComponent(msg)}`);
    } catch {
      setAiLoading(false);
    }
  };

  const updatedAt = price?.updated_at ?? fund?.updated_at;
  const isBond = instrument.instrument_type.toLowerCase().includes('bond');
  const isShare = instrument.instrument_type.toLowerCase().includes('share') ||
                  instrument.instrument_type.toLowerCase().includes('stock');

  return (
    <GlassCard noHover className="overflow-hidden">
      {/* ── Header (always visible) ─────────────────────── */}
      <button
        className="w-full flex items-center justify-between text-left gap-2"
        onClick={() => setExpanded(p => !p)}
      >
        <div className="flex items-center gap-3 min-w-0 flex-1">
          <div className="w-10 h-10 rounded-[12px] overflow-hidden flex-shrink-0 bg-white/60 flex items-center justify-center">
            {logoData?.url && !logoError ? (
              <img
                src={logoData.url}
                alt={instrument.ticker}
                onError={() => setLogoError(true)}
                className="w-full h-full object-contain p-0.5"
                loading="lazy"
              />
            ) : (
              <span className="text-xs font-bold text-[#007AFF] uppercase leading-none">
                {(instrument.ticker || '?').slice(0, 4)}
              </span>
            )}
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <p className="text-sm font-semibold text-[#1A1A1A] truncate max-w-[220px]">
                {instrument.name}
              </p>
              <TypeBadge type={instrument.instrument_type} />
            </div>
            <p className="text-xs text-[#888] mt-0.5 font-mono">
              {instrument.ticker}
              {instrument.isin ? <span className="ml-1.5 text-[#bbb]">· {instrument.isin}</span> : null}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-shrink-0">
          {/* Favorite star */}
          <button
            onClick={handleFav}
            className={`p-1.5 rounded-[8px] transition-colors ${
              favored ? 'text-[#FF9500] bg-[#FF9500]/10' : 'text-[#ccc] hover:text-[#FF9500] hover:bg-[#FF9500]/10'
            }`}
          >
            <Star size={14} fill={favored ? 'currentColor' : 'none'} />
          </button>

          {/* Price (collapsed) */}
          {price && !priceLoading && (
            <div className="text-right">
              <p className="text-sm font-bold text-[#1A1A1A]">{formatRub(price.price)}</p>
              {price.change_percent !== null && (
                <p className={`text-xs font-medium ${price.change_percent >= 0 ? 'text-[#34C759]' : 'text-[#FF3B30]'}`}>
                  {formatPercent(price.change_percent)}
                </p>
              )}
            </div>
          )}

          {expanded ? <ChevronUp size={16} className="text-[#999]" /> : <ChevronDown size={16} className="text-[#999]" />}
        </div>
      </button>

      {/* ── Expanded content ──────────────────────────── */}
      {expanded && (
        <div className="mt-4 pt-4 border-t border-white/30 space-y-4">
          {(priceLoading || fundLoading) && !price && !fund && (
            <div className="flex justify-center py-6"><Spinner size="md" /></div>
          )}

          {/* Price + currency grid */}
          {price && (
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-white/40 rounded-[14px] p-4 select-text">
                <p className="text-xs text-[#666] mb-1">Текущая цена</p>
                <p className="text-xl font-bold text-[#1A1A1A]">{formatRub(price.price)}</p>
                {price.change_percent !== null && (
                  <p className={`text-sm font-medium mt-0.5 ${price.change_percent >= 0 ? 'text-[#34C759]' : 'text-[#FF3B30]'}`}>
                    {formatPercent(price.change_percent)} за день
                  </p>
                )}
              </div>
              <div className="bg-white/40 rounded-[14px] p-4 select-text">
                <p className="text-xs text-[#666] mb-1">Валюта</p>
                <p className="text-base font-semibold text-[#1A1A1A]">{price.currency}</p>
                {instrument.isin && (
                  <p className="text-xs text-[#888] mt-0.5 font-mono break-all">{instrument.isin}</p>
                )}
              </div>
            </div>
          )}

          {/* Chart */}
          <CandleChart uid={instrument.uid} />

          {/* Fundamentals */}
          {hasFundamentals && (
            <div>
              <p className="text-sm font-semibold text-[#1A1A1A] mb-2">Фундаментальные показатели</p>
              <div className="bg-white/40 rounded-[14px] px-4 py-2">
                {fund!.market_capitalization != null && <FRow label="Капитализация" value={formatRub(fund!.market_capitalization, true)} />}
                {fund!.price_to_sales_ttm != null && <FRow label="P/S TTM" value={fund!.price_to_sales_ttm.toFixed(2)} />}
                {fund!.dividend_yield_daily_ttm != null && <FRow label="Дивидендная доходность" value={`${fund!.dividend_yield_daily_ttm.toFixed(2)}%`} />}
                {fund!.dividend_rate_ttm != null && <FRow label="Дивидендная выплата" value={formatRub(fund!.dividend_rate_ttm)} />}
                {fund!.beta != null && <FRow label="Beta" value={fund!.beta.toFixed(2)} />}
                {fund!.free_float != null && <FRow label="Free Float" value={`${fund!.free_float.toFixed(1)}%`} />}
                {fund!.high_price_last_52_weeks != null && <FRow label="52-нед. максимум" value={formatRub(fund!.high_price_last_52_weeks)} />}
                {fund!.low_price_last_52_weeks != null && <FRow label="52-нед. минимум" value={formatRub(fund!.low_price_last_52_weeks)} />}
                {fund!.average_daily_volume_last_10_days != null && <FRow label="Средний объём (10д)" value={fund!.average_daily_volume_last_10_days.toLocaleString('ru-RU')} />}
              </div>
            </div>
          )}

          {/* Bond-specific details */}
          {isBond && <BondDetails uid={instrument.uid} />}

          {/* Share dividends */}
          {isShare && <ShareDividends uid={instrument.uid} />}

          {/* Actions + data freshness */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <button
                onClick={runAi}
                disabled={aiLoading}
                className="flex items-center gap-2 px-4 py-2 glass-button rounded-[12px] text-sm font-medium"
              >
                <Bot size={15} />
                {aiLoading ? <><Spinner size="sm" className="ml-1" /> Открываю...</> : 'AI Анализ'}
              </button>
              <button
                onClick={handleRefresh}
                disabled={refreshing}
                className="p-2 rounded-[12px] bg-white/40 hover:bg-white/60 transition-colors disabled:opacity-50"
                title="Обновить данные"
              >
                <RefreshCw size={15} className={`text-[#666] ${refreshing ? 'animate-spin' : ''}`} />
              </button>
            </div>
            {updatedAt && (
              <p className="text-xs text-[#999]">
                Обновлено: {formatDateTime(typeof updatedAt === 'string' ? updatedAt : (updatedAt as Date).toISOString())}
              </p>
            )}
          </div>
        </div>
      )}
    </GlassCard>
  );
};

// ── Page ──────────────────────────────────────────────────────
export const InstrumentsPage: React.FC = () => {
  const location = useLocation();
  const params = new URLSearchParams(location.search);
  const initialQ = params.get('q') ?? '';

  const [query, setQuery] = useState(initialQ);
  const [submitted, setSubmitted] = useState(initialQ);
  const [recent, setRecent] = useState<string[]>(() => getRecent());
  const [favorites, setFavorites] = useState<InstrumentSearchResult[]>(() => getFavorites());

  useEffect(() => {
    if (initialQ) setSubmitted(initialQ);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const { data: searchData, isLoading: searchLoading, isFetching } = useQuery({
    queryKey: ['instruments', 'search', submitted],
    queryFn: () => instrumentsApi.search(submitted),
    enabled: submitted.length >= 1,
    staleTime: 1_800_000,
  });

  const search = useCallback((q: string = query) => {
    const trimmed = q.trim();
    if (!trimmed) return;
    setQuery(trimmed);
    setSubmitted(trimmed);
    setRecent(saveRecent(trimmed));
  }, [query]);

  const clearSearch = () => {
    setQuery('');
    setSubmitted('');
  };

  const refreshFavs = () => setFavorites(getFavorites());

  return (
    <div className="p-8 space-y-6 animate-fade-in">
      <header>
        <h1 className="text-3xl font-bold text-[#1A1A1A]">Финансовые инструменты</h1>
        <p className="text-[#666] mt-1">Поиск, анализ и мониторинг через T-Bank Invest API</p>
      </header>

      {/* ── Search bar ─────────────────────────────────── */}
      <GlassCard noHover padding="p-4">
        <div className="flex gap-3">
          <div className="relative flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#999]" />
            <input
              className="glass-input w-full pl-9 pr-10 py-2.5 rounded-[12px] text-sm"
              placeholder="Тикер, название или ISIN (SBER, Газпром, RU000A0ZZ123)"
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && search()}
              autoFocus
            />
            {query && (
              <button
                onClick={clearSearch}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[#999] hover:text-[#666]"
              >
                <X size={14} />
              </button>
            )}
          </div>
          <button
            onClick={() => search()}
            disabled={!query.trim() || searchLoading}
            className="px-6 py-2.5 bg-[#007AFF] text-white rounded-[12px] text-sm font-semibold hover:bg-[#0066DD] transition-colors disabled:opacity-60 flex items-center gap-2"
          >
            {isFetching ? <Spinner size="sm" className="border-white/20 border-t-white" /> : <Search size={16} />}
            Найти
          </button>
        </div>
        {searchData?.cached && <p className="text-xs text-[#FF9500] mt-2 ml-1">Результаты из кэша</p>}
      </GlassCard>

      {/* ── Search results ─────────────────────────────── */}
      {submitted && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#1A1A1A]">
              Результаты поиска
              {searchData && (
                <span className="text-sm font-normal text-[#999] ml-2">({searchData.total})</span>
              )}
            </h2>
            <button
              onClick={clearSearch}
              className="text-sm text-[#007AFF] hover:underline flex items-center gap-1"
            >
              <X size={13} /> Сбросить
            </button>
          </div>
          {searchLoading ? (
            <GlassCard noHover><div className="flex justify-center py-10"><Spinner size="lg" /></div></GlassCard>
          ) : !searchData?.items.length ? (
            <GlassCard noHover>
              <div className="flex flex-col items-center py-10 text-center">
                <Search size={28} className="text-[#ccc] mb-3" />
                <p className="text-sm font-medium text-[#666]">Ничего не найдено</p>
                <p className="text-xs text-[#999] mt-1">По запросу «{submitted}» инструменты не найдены</p>
              </div>
            </GlassCard>
          ) : (
            <div className="space-y-3">
              {searchData.items.map(instr => (
                <InstrumentCard
                  key={instr.uid}
                  instrument={instr}
                  onFavChange={refreshFavs}
                />
              ))}
            </div>
          )}
        </section>
      )}

      {/* ── Recent searches ────────────────────────────── */}
      {recent.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-3">
            <Clock size={15} className="text-[#666]" />
            <h2 className="text-base font-semibold text-[#1A1A1A]">Недавние запросы</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {recent.map(r => (
              <div key={r} className="flex items-center gap-1 bg-white/50 rounded-[20px] px-3 py-1.5 group">
                <button
                  onClick={() => search(r)}
                  className="text-sm text-[#1A1A1A] hover:text-[#007AFF] transition-colors font-medium"
                >
                  {r}
                </button>
                <button
                  onClick={() => setRecent(removeRecent(r))}
                  className="text-[#ccc] hover:text-[#FF3B30] transition-colors opacity-0 group-hover:opacity-100 ml-1"
                >
                  <X size={11} />
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* ── Favorites ──────────────────────────────────── */}
      {favorites.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center gap-2">
            <Star size={15} className="text-[#FF9500]" fill="currentColor" />
            <h2 className="text-base font-semibold text-[#1A1A1A]">
              Избранное
              <span className="text-sm font-normal text-[#999] ml-2">({favorites.length})</span>
            </h2>
          </div>
          <div className="space-y-3">
            {favorites.map(instr => (
              <InstrumentCard
                key={instr.uid}
                instrument={instr}
                onFavChange={refreshFavs}
              />
            ))}
          </div>
        </section>
      )}

      {/* ── Top by sector ───────────────────────────────── */}
      <section className="space-y-4">
        <div className="flex items-center gap-2">
          <TrendingUp size={15} className="text-[#007AFF]" />
          <h2 className="text-base font-semibold text-[#1A1A1A]">Топ бумаг по секторам</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {SECTOR_TOP.map(({ sector, tickers }) => (
            <GlassCard key={sector} noHover padding="p-4">
              <div className="flex items-center gap-2 mb-3">
                <BarChart3 size={14} className="text-[#007AFF]" />
                <p className="text-sm font-semibold text-[#1A1A1A]">{sector}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {tickers.map(({ ticker, name }) => (
                  <button
                    key={ticker}
                    onClick={() => search(ticker)}
                    title={name}
                    className="flex flex-col items-center px-3 py-1.5 bg-white/50 hover:bg-[#007AFF]/10 hover:text-[#007AFF] rounded-[10px] transition-colors group"
                  >
                    <span className="text-xs font-bold tracking-wide">{ticker}</span>
                    <span className="text-[10px] text-[#999] group-hover:text-[#007AFF]/70 mt-0.5 max-w-[60px] truncate">{name}</span>
                  </button>
                ))}
              </div>
            </GlassCard>
          ))}
        </div>
      </section>
    </div>
  );
};
