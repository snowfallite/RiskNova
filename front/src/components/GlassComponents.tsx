import React, { ReactNode } from 'react';

// --- Primitives ---

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  onClick?: () => void;
  hoverEffect?: boolean;
}

export const GlassCard: React.FC<GlassCardProps> = ({ children, className = '', onClick, hoverEffect = false }) => {
  return (
    <div 
      onClick={onClick}
      className={`
        glass-panel rounded-[24px] p-6 relative overflow-hidden transition-all duration-500 ease-[cubic-bezier(0.23,1,0.32,1)]
        ${hoverEffect ? 'glass-card-hover cursor-pointer' : ''}
        ${className}
      `}
    >
      {/* Glossy Reflection Gradient at top */}
      <div className="absolute top-0 left-0 right-0 h-[1px] bg-gradient-to-r from-transparent via-white/20 to-transparent opacity-50"></div>
      {children}
    </div>
  );
};

interface GlassButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
}

export const GlassButton: React.FC<GlassButtonProps> = ({ 
  children, 
  className = '', 
  variant = 'secondary', 
  size = 'md',
  ...props 
}) => {
  const baseStyles = "relative overflow-hidden rounded-[16px] font-medium transition-all duration-300 backdrop-blur-md flex items-center justify-center gap-2";
  
  const variants = {
    primary: "bg-[#D4FF00]/80 hover:bg-[#D4FF00] text-black shadow-[0_0_20px_rgba(212,255,0,0.3)] hover:shadow-[0_0_30px_rgba(212,255,0,0.5)] border border-[#D4FF00]/50",
    secondary: "bg-white/5 hover:bg-white/10 text-white border border-white/10 hover:border-white/20",
    danger: "bg-red-500/20 hover:bg-red-500/30 text-red-200 border border-red-500/20 hover:border-red-500/40",
    ghost: "bg-transparent text-white/70 hover:text-white hover:bg-white/10"
  };

  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-5 py-2.5 text-sm",
    lg: "px-8 py-3 text-base"
  };

  return (
    <button 
      className={`${baseStyles} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
};

export const GlassInput: React.FC<React.InputHTMLAttributes<HTMLInputElement>> = (props) => {
  return (
    <div className="relative group w-full">
      <input 
        className="w-full bg-white bg-opacity-5 border-b border-white/10 px-4 py-3 text-white placeholder-white/30 focus:outline-none focus:bg-white focus:bg-opacity-10 focus:border-[#D4FF00] transition-all duration-300 rounded-t-lg"
        {...props}
      />
      <div className="absolute bottom-0 left-0 w-0 h-[1px] bg-[#D4FF00] group-focus-within:w-full transition-all duration-500 ease-out"></div>
    </div>
  );
};

export const TrendBadge: React.FC<{ value: number }> = ({ value }) => {
  const isPositive = value >= 0;
  return (
    <span className={`
      inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold backdrop-blur-sm
      ${isPositive ? 'bg-[#34C759]/20 text-[#34C759] border border-[#34C759]/20' : 'bg-[#FF3B30]/20 text-[#FF3B30] border border-[#FF3B30]/20'}
    `}>
      {isPositive ? '↑' : '↓'} {Math.abs(value)}%
    </span>
  );
};

// --- Typography ---

export const DisplayText: React.FC<{ children: ReactNode; className?: string }> = ({ children, className = '' }) => (
  <h1 className={`font-display font-semibold tracking-tight ${className}`}>{children}</h1>
);

export const BodyText: React.FC<{ children: ReactNode; className?: string }> = ({ children, className = '' }) => (
  <p className={`font-sans text-white/60 font-normal leading-relaxed ${className}`}>{children}</p>
);

// --- Table Wrapper ---

export const GlassTable: React.FC<{ headers: string[]; children: ReactNode }> = ({ headers, children }) => {
  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="border-b border-white/10">
            {headers.map((h, i) => (
              <th key={i} className="py-4 px-4 text-xs font-medium text-white/40 uppercase tracking-wider">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/5">
          {children}
        </tbody>
      </table>
    </div>
  );
};

export const TableRow: React.FC<{ children: ReactNode; onClick?: () => void }> = ({ children, onClick }) => (
  <tr 
    onClick={onClick}
    className="hover:bg-white/5 transition-colors duration-200 cursor-pointer group"
  >
    {children}
  </tr>
);

export const TableCell: React.FC<{ children: ReactNode; className?: string }> = ({ children, className = '' }) => (
  <td className={`py-4 px-4 text-sm text-white/80 group-hover:text-white transition-colors ${className}`}>
    {children}
  </td>
);
