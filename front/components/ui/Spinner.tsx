import React from 'react';

interface SpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export const Spinner: React.FC<SpinnerProps> = ({ size = 'md', className = '' }) => {
  const sizeMap = { sm: 'w-4 h-4', md: 'w-6 h-6', lg: 'w-10 h-10' };
  return (
    <div
      className={`${sizeMap[size]} border-2 border-[#007AFF]/20 border-t-[#007AFF] rounded-full animate-spin ${className}`}
    />
  );
};

export const FullPageSpinner: React.FC = () => (
  <div className="flex items-center justify-center h-full min-h-[200px]">
    <Spinner size="lg" />
  </div>
);
