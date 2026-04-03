import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Eye, EyeOff, TrendingUp, AlertCircle } from 'lucide-react';
import { useAuthStore } from '../store/auth.store';
import { GlassCard } from '../components/GlassCard';
import { extractApiError } from '../utils/errors';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isAuthenticated, isLoading } = useAuthStore();

  const [formData, setFormData] = useState({ login: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname ?? '/';

  useEffect(() => {
    if (isAuthenticated) navigate(from, { replace: true });
  }, [isAuthenticated, navigate, from]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await login(formData.login, formData.password);
      navigate(from, { replace: true });
    } catch (err: unknown) {
      setError(extractApiError(err, 'Неверный логин или пароль'));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 relative overflow-hidden">
      {/* Decorative blurs */}
      <div className="fixed -top-32 -right-32 w-96 h-96 bg-[#007AFF]/15 rounded-full blur-[100px] pointer-events-none" />
      <div className="fixed -bottom-32 -left-32 w-96 h-96 bg-[#34C759]/10 rounded-full blur-[100px] pointer-events-none" />

      <div className="w-full max-w-sm animate-fade-in">
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <div className="w-16 h-16 rounded-[20px] bg-[#007AFF] flex items-center justify-center mb-4 shadow-[0_8px_32px_rgba(0,122,255,0.3)]">
            <TrendingUp size={32} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold text-[#1A1A1A]">RiskNova</h1>
          <p className="text-sm text-[#666666] mt-1">Аналитическая платформа</p>
        </div>

        <GlassCard noHover padding="p-8">
          <h2 className="text-xl font-semibold text-[#1A1A1A] mb-6 text-center">Вход в систему</h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-[#666666] mb-1.5">Логин</label>
              <input
                type="text"
                value={formData.login}
                onChange={(e) => setFormData((p) => ({ ...p, login: e.target.value }))}
                className="glass-input w-full px-4 py-2.5 rounded-[12px] text-sm text-[#1A1A1A] placeholder-[#999]"
                placeholder="Введите логин"
                required
                autoFocus
                autoComplete="username"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-[#666666] mb-1.5">Пароль</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={formData.password}
                  onChange={(e) => setFormData((p) => ({ ...p, password: e.target.value }))}
                  className="glass-input w-full px-4 py-2.5 pr-11 rounded-[12px] text-sm text-[#1A1A1A] placeholder-[#999]"
                  placeholder="Введите пароль"
                  required
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((p) => !p)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#999] hover:text-[#666] transition-colors"
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {error && (
              <div className="flex items-center gap-2 p-3 bg-[#FF3B30]/10 border border-[#FF3B30]/20 rounded-[12px]">
                <AlertCircle size={16} className="text-[#FF3B30] flex-shrink-0" />
                <p className="text-sm text-[#FF3B30]">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 bg-[#007AFF] hover:bg-[#0066DD] text-white rounded-[12px] text-sm font-semibold transition-all duration-200 shadow-[0_4px_16px_rgba(0,122,255,0.3)] hover:shadow-[0_6px_24px_rgba(0,122,255,0.4)] disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {isLoading ? 'Вход...' : 'Войти'}
            </button>
          </form>
        </GlassCard>
      </div>
    </div>
  );
};
