/** Format number as Russian rubles */
export const formatRub = (value: number, compact = false): string => {
  if (compact) {
    if (Math.abs(value) >= 1_000_000_000) return `₽${(value / 1_000_000_000).toFixed(1)}B`;
    if (Math.abs(value) >= 1_000_000) return `₽${(value / 1_000_000).toFixed(1)}M`;
    if (Math.abs(value) >= 1_000) return `₽${(value / 1_000).toFixed(1)}K`;
  }
  return new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
};

/** Format percent with sign */
export const formatPercent = (value: number, decimals = 2): string => {
  const sign = value >= 0 ? '+' : '';
  return `${sign}${value.toFixed(decimals)}%`;
};

/** Format date to locale string */
export const formatDate = (dateStr: string | null | undefined): string => {
  if (!dateStr) return '—';
  return new Date(dateStr).toLocaleDateString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });
};

/** Format datetime in Moscow timezone (UTC+3) */
export const formatDateTime = (dateStr: string | null | undefined): string => {
  if (!dateStr) return '—';
  return new Date(dateStr).toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Moscow',
  });
};

/** Map risk profile key to Russian label */
export const riskProfileLabel = (profile: string): string => {
  const map: Record<string, string> = {
    conservative: 'Консервативный',
    moderate: 'Умеренный',
    aggressive: 'Агрессивный',
  };
  return map[profile] ?? profile;
};

/** Map instrument type to Russian label */
export const instrumentTypeLabel = (type: string): string => {
  const map: Record<string, string> = {
    share: 'Акция',
    bond: 'Облигация',
    etf: 'ETF',
    futures: 'Фьючерс',
    currency: 'Валюта',
    unknown: 'Неизвестно',
  };
  return map[type] ?? type;
};

/**
 * Format a Date as "DD.MM, HH:MM" using local browser time.
 * Avoids timezone-conversion bugs from toLocaleString with timeZone option.
 */
export const fmtTs = (d: Date): string => {
  const day   = String(d.getDate()).padStart(2, '0');
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const hh    = String(d.getHours()).padStart(2, '0');
  const mm    = String(d.getMinutes()).padStart(2, '0');
  return `${day}.${month}, ${hh}:${mm}`;
};

/** Truncate text */
export const truncate = (text: string, maxLen = 40): string =>
  text.length > maxLen ? `${text.slice(0, maxLen)}…` : text;
