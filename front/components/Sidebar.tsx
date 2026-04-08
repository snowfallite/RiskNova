import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, Users, Briefcase, Bot,
  BarChart3, ShieldCheck, FileText,
  ChevronLeft, ChevronRight, LogOut,
} from 'lucide-react';
import { useAuthStore } from '../store/auth.store';

interface SidebarProps {
  isOpen: boolean;
  setIsOpen: (v: boolean) => void;
}

interface NavItem {
  to: string;
  label: string;
  icon: React.ElementType;
  adminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Главная', icon: LayoutDashboard },
  { to: '/clients', label: 'Клиенты', icon: Users },
  { to: '/portfolios', label: 'Портфели', icon: Briefcase },
  { to: '/instruments', label: 'Инструменты', icon: BarChart3 },
  { to: '/disclosure', label: 'Отчётность', icon: FileText },
  { to: '/ai', label: 'ИИ Агент', icon: Bot },
  { to: '/admin', label: 'Администрирование', icon: ShieldCheck, adminOnly: true },
];

export const Sidebar: React.FC<SidebarProps> = ({ isOpen, setIsOpen }) => {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const visibleItems = NAV_ITEMS.filter(
    (item) => !item.adminOnly || user?.role === 'admin',
  );

  return (
    <aside
      className={`glass-sidebar fixed top-0 left-0 h-screen z-40 flex flex-col transition-all duration-300 ease-[cubic-bezier(0.4,0,0.2,1)] ${
        isOpen ? 'w-64' : 'w-[72px]'
      }`}
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-4 border-b border-white/20">
        <div className="w-12 h-12 rounded-[14px] overflow-hidden flex-shrink-0 bg-white flex items-center justify-center shadow-sm">
          <img src="/logo.jpg" alt="RiskNova" className="w-10 h-10 object-contain" />
        </div>
        {isOpen && (
          <div className="overflow-hidden">
            <p className="font-bold text-[#1A1A1A] text-sm leading-tight">RiskNova</p>
            <p className="text-[10px] text-[#666] leading-tight">Аналитика</p>
          </div>
        )}
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto overflow-x-hidden">
        {visibleItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-[14px] transition-all duration-200 group ${
                isActive
                  ? 'bg-[#007AFF]/15 text-[#007AFF]'
                  : 'text-[#666666] hover:bg-white/40 hover:text-[#1A1A1A]'
              }`
            }
            title={!isOpen ? label : undefined}
          >
            {({ isActive }) => (
              <>
                <Icon
                  size={20}
                  className={`flex-shrink-0 ${isActive ? 'text-[#007AFF]' : 'text-[#999]'}`}
                />
                {isOpen && (
                  <span className="text-sm font-medium truncate">{label}</span>
                )}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User + collapse */}
      <div className="px-3 py-4 border-t border-white/20 space-y-2">
        {isOpen && user && (
          <div className="px-3 py-2">
            <p className="text-sm font-medium text-[#1A1A1A] truncate">{user.full_name}</p>
            <p className="text-xs text-[#666]">{user.role === 'admin' ? 'Администратор' : 'Аналитик'}</p>
          </div>
        )}
        <button
          onClick={handleLogout}
          className="flex items-center gap-3 w-full px-3 py-2.5 rounded-[14px] text-[#FF3B30] hover:bg-[#FF3B30]/10 transition-colors"
          title={!isOpen ? 'Выйти' : undefined}
        >
          <LogOut size={20} className="flex-shrink-0" />
          {isOpen && <span className="text-sm font-medium">Выйти</span>}
        </button>
        <button
          onClick={() => setIsOpen(!isOpen)}
          className="flex items-center gap-3 w-full px-3 py-2.5 rounded-[14px] text-[#666] hover:bg-white/40 transition-colors"
        >
          {isOpen ? (
            <>
              <ChevronLeft size={20} className="flex-shrink-0" />
              <span className="text-sm font-medium">Свернуть</span>
            </>
          ) : (
            <ChevronRight size={20} className="flex-shrink-0 mx-auto" />
          )}
        </button>
      </div>
    </aside>
  );
};
