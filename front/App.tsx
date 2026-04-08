import React, { useEffect, useState } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

import { Sidebar } from './components/Sidebar';
import { ProtectedRoute } from './components/ProtectedRoute';
import { ErrorBoundary } from './components/ui/ErrorBoundary';

import { LoginPage } from './pages/Login';
import { DashboardPage } from './pages/Dashboard';
import { ClientsPage } from './pages/Clients';
import { PortfoliosPage } from './pages/Portfolios';
import { PortfolioDetailPage } from './pages/PortfolioDetail';
import { InstrumentsPage } from './pages/Instruments';
import { AIAgentPage } from './pages/AIAgent';
import { DisclosurePage } from './pages/Disclosure';
import { AdminPage } from './pages/Admin';

import { useAuthStore } from './store/auth.store';

// App shell with sidebar + content
const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(true);

  return (
    <div className="min-h-screen flex">
      <Sidebar isOpen={sidebarOpen} setIsOpen={setSidebarOpen} />
      <main
        className="flex-1 overflow-auto transition-all duration-300 ease-[cubic-bezier(0.4,0,0.2,1)]"
        style={{ marginLeft: sidebarOpen ? '16rem' : '72px' }}
      >
        <ErrorBoundary>
          {children}
        </ErrorBoundary>
      </main>
    </div>
  );
};

const App: React.FC = () => {
  const { hydrate, isAuthenticated } = useAuthStore();

  // Hydrate auth state on first load
  useEffect(() => {
    if (isAuthenticated) hydrate();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <Routes>
      {/* Public */}
      <Route path="/login" element={<LoginPage />} />

      {/* Protected */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell>
              <DashboardPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/clients"
        element={
          <ProtectedRoute>
            <AppShell>
              <ClientsPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/portfolios"
        element={
          <ProtectedRoute>
            <AppShell>
              <PortfoliosPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/portfolios/:id"
        element={
          <ProtectedRoute>
            <AppShell>
              <PortfolioDetailPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/instruments"
        element={
          <ProtectedRoute>
            <AppShell>
              <InstrumentsPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/ai"
        element={
          <ProtectedRoute>
            <AppShell>
              <AIAgentPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/disclosure"
        element={
          <ProtectedRoute>
            <AppShell>
              <DisclosurePage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute requiredRole="admin">
            <AppShell>
              <AdminPage />
            </AppShell>
          </ProtectedRoute>
        }
      />

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default App;
