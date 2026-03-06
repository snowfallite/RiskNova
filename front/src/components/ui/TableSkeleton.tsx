import React from 'react';
import { cn } from '../../utils/cn';

interface TableSkeletonProps {
  rows?: number;
  cols?: number;
  className?: string;
}

export const TableSkeleton: React.FC<TableSkeletonProps> = ({ rows = 5, cols = 6, className }) => {
  return (
    <div className={cn("w-full overflow-hidden rounded-xl border border-white/10 bg-white/5 backdrop-blur-md", className)}>
      <table className="w-full text-sm text-left">
        <thead className="text-xs uppercase border-b border-white/10 bg-white/5">
          <tr>
            {Array.from({ length: cols }).map((_, i) => (
              <th key={i} className="px-4 py-3">
                <div className="h-4 bg-white/10 rounded animate-pulse w-24"></div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/5">
          {Array.from({ length: rows }).map((_, rowIndex) => (
            <tr key={rowIndex}>
              {Array.from({ length: cols }).map((_, colIndex) => (
                <td key={colIndex} className="px-4 py-4">
                  <div className="h-4 bg-white/5 rounded animate-pulse w-full max-w-[120px]"></div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
