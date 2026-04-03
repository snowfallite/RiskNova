import React from 'react';
import { LucideIcon } from 'lucide-react';

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon: Icon,
  title,
  description,
  action,
}) => (
  <div className="flex flex-col items-center justify-center py-16 text-center">
    <div className="w-16 h-16 rounded-full bg-[#007AFF]/10 flex items-center justify-center mb-4">
      <Icon size={28} className="text-[#007AFF]" />
    </div>
    <h3 className="text-lg font-semibold text-[#1A1A1A] mb-1">{title}</h3>
    {description && <p className="text-sm text-[#666666] mb-4 max-w-xs">{description}</p>}
    {action}
  </div>
);
