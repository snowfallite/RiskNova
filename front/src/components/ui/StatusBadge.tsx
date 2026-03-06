import React from 'react';
import { cn } from '../../utils/cn';

interface StatusBadgeProps {
  status: 'done' | 'pending' | 'processing' | 'error';
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className }) => {
  const styles = {
    done: 'bg-green-500/10 text-green-400 border-green-500/20',
    pending: 'bg-gray-500/10 text-gray-400 border-gray-500/20',
    processing: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20 animate-pulse',
    error: 'bg-red-500/10 text-red-400 border-red-500/20',
  };

  return (
    <span className={cn("inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border", styles[status], className)}>
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </span>
  );
};
