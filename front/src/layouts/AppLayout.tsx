import React, { useState, useEffect } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/auth';
import { 
  Activity, PieChart, Users, Bot, Briefcase, FileText, Settings, LogOut, Menu, X, ShieldAlert, ChevronLeft, ChevronRight
} from 'lucide-react';
import { cn } from '../utils/cn';

const NavItems = [
  { id: 'dashboard', label: 'Dashboard', icon: Activity, path: '/' },
  { id: 'issuers', label: 'Issuers', icon: PieChart, path: '/issuers' },
  { id: 'instruments', label: 'Instruments', icon: Activity, path: '/instruments' },
  { id: 'clients', label: 'Clients', icon: Users, path: '/clients' },
  { id: 'ai-agent', label: 'AI Agent', icon: Bot, path: '/ai' },
  { id: 'portfolios', label: 'Portfolios', icon: Briefcase, path: '/portfolios' },
  { id: 'reports', label: 'Reports', icon: FileText, path: '/reports' },
];

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkMobile = () => {
      const mobile = window.innerWidth < 1024;
      setIsMobile(mobile);
      if (!mobile) setIsSidebarOpen(true);
      else setIsSidebarOpen(false);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const navItems = [...NavItems];
  if (user?.role === 'admin') {
    navItems.push({ id: 'admin', label: 'Admin', icon: ShieldAlert, path: '/admin' });
  }

  return (
    <div className="flex h-screen w-full overflow-hidden bg-transparent">
      {/* Mobile Sidebar Overlay */}
      {isMobile && isSidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 backdrop-blur-sm"
          onClick={() => setIsSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside 
        className={cn(
          "fixed lg:static inset-y-0 left-0 z-50 flex flex-col bg-[#0a0a0a]/80 backdrop-blur-xl border-r border-white/10 transition-all duration-300 ease-in-out",
          isSidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0",
          isCollapsed ? "w-[80px]" : "w-[260px]"
        )}
      >
        <div className={cn("p-6 flex items-center", isCollapsed ? "justify-center" : "justify-between")}>
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#D4FF00] to-[#0A84FF] flex items-center justify-center shadow-[0_0_15px_rgba(212,255,0,0.3)] shrink-0">
              <span className="text-black font-bold text-sm">R</span>
            </div>
            {!isCollapsed && <span className="text-xl font-medium tracking-tight text-white whitespace-nowrap">RiskNova</span>}
          </div>
          {isMobile ? (
            <button onClick={() => setIsSidebarOpen(false)} className="text-white/50 hover:text-white">
              <X size={20} />
            </button>
          ) : (
            !isCollapsed && (
              <button onClick={() => setIsCollapsed(true)} className="text-white/50 hover:text-white hidden lg:block">
                <ChevronLeft size={20} />
              </button>
            )
          )}
        </div>

        {isCollapsed && !isMobile && (
          <button 
            onClick={() => setIsCollapsed(false)} 
            className="mx-auto mb-4 text-white/50 hover:text-white hidden lg:block"
          >
            <ChevronRight size={20} />
          </button>
        )}

        <nav className="flex-1 px-4 py-2 space-y-2 overflow-y-auto overflow-x-hidden">
          {navItems.map((item) => (
            <NavLink
              key={item.id}
              to={item.path}
              title={isCollapsed ? item.label : undefined}
              className={({ isActive }) => cn(
                "flex items-center rounded-xl text-sm transition-all duration-200",
                isCollapsed ? "justify-center p-3" : "gap-3 px-4 py-3",
                isActive 
                  ? "bg-white/10 text-white font-medium shadow-[inset_0_1px_0_rgba(255,255,255,0.1)]" 
                  : "text-white/50 hover:bg-white/5 hover:text-white/80"
              )}
              onClick={() => isMobile && setIsSidebarOpen(false)}
            >
              <item.icon size={20} className={cn("transition-colors shrink-0")} />
              {!isCollapsed && <span className="whitespace-nowrap">{item.label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-white/10 flex flex-col gap-2">
          {/* User Profile in Sidebar */}
          <div className={cn(
            "flex items-center p-2 rounded-xl bg-white/5 border border-white/10 mb-2",
            isCollapsed ? "justify-center" : "gap-3"
          )}>
            <div className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center text-sm font-medium border border-white/20 shrink-0 text-white">
              {user?.first_name?.[0]}{user?.last_name?.[0]}
            </div>
            {!isCollapsed && (
              <div className="flex flex-col overflow-hidden">
                <span className="text-sm text-white font-medium truncate">
                  {user?.first_name} {user?.last_name}
                </span>
                <span className="text-xs text-white/50 capitalize truncate">
                  {user?.role}
                </span>
              </div>
            )}
          </div>

          <NavLink
            to="/profile"
            title={isCollapsed ? "Profile" : undefined}
            className={({ isActive }) => cn(
              "flex items-center rounded-xl text-sm transition-all duration-200",
              isCollapsed ? "justify-center p-3" : "gap-3 px-4 py-3",
              isActive 
                ? "bg-white/10 text-white font-medium" 
                : "text-white/50 hover:bg-white/5 hover:text-white/80"
            )}
            onClick={() => isMobile && setIsSidebarOpen(false)}
          >
            <Settings size={20} className="shrink-0" />
            {!isCollapsed && <span>Profile</span>}
          </NavLink>
          <button 
            onClick={handleLogout}
            title={isCollapsed ? "Logout" : undefined}
            className={cn(
              "flex items-center rounded-xl text-sm text-red-400/70 hover:bg-red-500/10 hover:text-red-400 transition-all duration-200",
              isCollapsed ? "justify-center p-3" : "gap-3 px-4 py-3 w-full"
            )}
          >
            <LogOut size={20} className="shrink-0" />
            {!isCollapsed && <span>Logout</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col h-full overflow-hidden relative z-10">
        {/* Header */}
        <header className="h-16 flex items-center justify-between px-6 border-b border-white/10 bg-[#0a0a0a]/50 backdrop-blur-md">
          <div className="flex items-center gap-4">
            {isMobile && (
              <button onClick={() => setIsSidebarOpen(true)} className="text-white/70 hover:text-white">
                <Menu size={24} />
              </button>
            )}
          </div>
          <div className="flex items-center gap-4">
            {/* Header actions can go here if needed in the future */}
          </div>
        </header>

        {/* Scrollable Content Area */}
        <div className="flex-1 overflow-auto p-4 md:p-8">
          <div className="max-w-7xl mx-auto h-full">
            <Outlet />
          </div>
        </div>
      </main>
    </div>
  );
};
