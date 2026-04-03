import React from 'react';
import type { RiskProfile } from '../../types';

// Generic badge
interface BadgeProps {
  children: React.ReactNode;
  variant?: 'blue' | 'green' | 'red' | 'orange' | 'gray';
  size?: 'sm' | 'md';
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'blue',
  size = 'md',
  className = '',
}) => {
  const variantClasses: Record<string, string> = {
    blue: 'bg-[#007AFF]/15 text-[#007AFF] border-[#007AFF]/20',
    green: 'bg-[#34C759]/15 text-[#34C759] border-[#34C759]/20',
    red: 'bg-[#FF3B30]/15 text-[#FF3B30] border-[#FF3B30]/20',
    orange: 'bg-[#FF9500]/15 text-[#FF9500] border-[#FF9500]/20',
    gray: 'bg-[#666]/15 text-[#666] border-[#666]/20',
  };
  const sizeClasses: Record<string, string> = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-xs',
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border font-medium ${variantClasses[variant]} ${sizeClasses[size]} ${className}`}
    >
      {children}
    </span>
  );
};

// Specialized risk profile badge
interface RiskBadgeProps {
  profile: RiskProfile | string;
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({ profile }) => {
  const config: Record<string, { label: string; variant: BadgeProps['variant'] }> = {
    conservative: { label: 'Консервативный', variant: 'green' },
    moderate: { label: 'Умеренный', variant: 'blue' },
    aggressive: { label: 'Агрессивный', variant: 'red' },
  };
  const { label, variant } = config[profile] ?? { label: profile, variant: 'gray' };
  return <Badge variant={variant}>{label}</Badge>;
};

// Instrument type badge
interface TypeBadgeProps {
  type: string;
}

export const TypeBadge: React.FC<TypeBadgeProps> = ({ type }) => {
  const config: Record<string, { label: string; variant: BadgeProps['variant'] }> = {
    share: { label: 'Акция', variant: 'blue' },
    bond: { label: 'Облигация', variant: 'green' },
    etf: { label: 'ETF', variant: 'orange' },
    futures: { label: 'Фьючерс', variant: 'red' },
    currency: { label: 'Валюта', variant: 'gray' },
  };
  const { label, variant } = config[type] ?? { label: type, variant: 'gray' };
  return <Badge variant={variant}>{label}</Badge>;
};

// Role badge
interface RoleBadgeProps {
  role: string;
}

export const RoleBadge: React.FC<RoleBadgeProps> = ({ role }) => {
  return (
    <Badge variant={role === 'admin' ? 'red' : 'blue'}>
      {role === 'admin' ? 'Администратор' : 'Аналитик'}
    </Badge>
  );
};
