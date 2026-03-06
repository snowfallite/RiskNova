import React, { Suspense, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useAuthStore } from './store/auth';
import { setupMocks } from './api/mocks';
import { AppLayout } from './layouts/AppLayout';
import { AuthLayout } from './layouts/AuthLayout';

import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { Issuers } from './pages/Issuers';
import { Instruments } from './pages/Instruments';
import { Clients } from './pages/Clients';
import { Portfolios } from './pages/Portfolios';
import { Reports } from './pages/Reports';
import { AIAgent } from './pages/AIAgent';
import { Profile } from './pages/Profile';
import { Admin } from './pages/Admin';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const PrivateRoute = ({ children, requireAdmin }: { children: React.ReactNode, requireAdmin?: boolean }) => {
  const { isAuthenticated, user } = useAuthStore();
  
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (requireAdmin && user?.role !== 'admin') return <Navigate to="/" replace />;
  
  return <>{children}</>;
};

const App = () => {
  useEffect(() => {
    if (import.meta.env.VITE_USE_MOCK === 'true' || true) { // Force true for now
      setupMocks();
    }
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Suspense fallback={<div className="flex h-screen items-center justify-center text-white">Loading...</div>}>
          <Routes>
            <Route element={<AuthLayout />}>
              <Route path="/login" element={<Login />} />
            </Route>

            <Route element={<PrivateRoute><AppLayout /></PrivateRoute>}>
              <Route path="/" element={<Dashboard />} />
              <Route path="/issuers" element={<Issuers />} />
              <Route path="/instruments" element={<Instruments />} />
              <Route path="/clients" element={<Clients />} />
              <Route path="/portfolios" element={<Portfolios />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/ai" element={<AIAgent />} />
              <Route path="/profile" element={<Profile />} />
              
              <Route path="/admin/*" element={
                <PrivateRoute requireAdmin>
                  <Admin />
                </PrivateRoute>
              } />
            </Route>
            
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </QueryClientProvider>
  );
};

export default App;
