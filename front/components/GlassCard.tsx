import React from 'react';

interface GlassCardProps {
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
  noHover?: boolean;
  padding?: string;
}

export const GlassCard: React.FC<GlassCardProps> = ({
  children,
  className = '',
  onClick,
  noHover = false,
  padding = 'p-5',
}) => (
  <div
    onClick={onClick}
    className={`glass-card rounded-[20px] ${padding} transition-all duration-300 ease-[cubic-bezier(0.4,0,0.2,1)] ${
      noHover ? '' : 'cursor-pointer'
    } ${className}`}
  >
    {children}
  </div>
);
