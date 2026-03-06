import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { useAuthStore } from '../store/auth';
import { apiClient } from '../api/client';
import { GlassCard, GlassInput, GlassButton, DisplayText, BodyText } from '../components/GlassComponents';
import { Lock } from 'lucide-react';

const loginSchema = z.object({
  email: z.string().email('Invalid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const login = useAuthStore((state) => state.login);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormValues) => {
    try {
      setError(null);
      const response = await apiClient.post('/auth/login', data);
      const accessToken = response.data.data.access_token;
      await login(accessToken);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.error?.message || 'Failed to login');
    }
  };

  return (
    <div className="w-full h-full flex items-center justify-center relative z-20 px-4">
      <GlassCard className="w-full max-w-md p-8 animate-in zoom-in-95 duration-500">
        <div className="flex flex-col items-center text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-[#D4FF00] shadow-[0_0_40px_rgba(212,255,0,0.3)] flex items-center justify-center mb-6">
            <Lock size={32} className="text-black" />
          </div>
          <DisplayText className="text-3xl mb-2">Welcome Back</DisplayText>
          <BodyText>Enter your credentials to access the terminal.</BodyText>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-white/50 ml-1">Email</label>
            <GlassInput
              {...register('email')}
              type="email"
              placeholder="admin@risknova.ru"
              className="w-full"
            />
            {errors.email && <p className="text-red-400 text-xs mt-1">{errors.email.message}</p>}
          </div>
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-white/50 ml-1">Password</label>
            <GlassInput
              {...register('password')}
              type="password"
              placeholder="••••••••"
              className="w-full"
            />
            {errors.password && <p className="text-red-400 text-xs mt-1">{errors.password.message}</p>}
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-200 text-sm text-center">
              {error}
            </div>
          )}

          <GlassButton
            type="submit"
            disabled={isSubmitting}
            variant="primary"
            className="w-full mt-4"
          >
            {isSubmitting ? 'Authenticating...' : 'Authenticate'}
          </GlassButton>
        </form>

        <div className="mt-8 text-center">
          <BodyText className="text-xs">RiskNova &copy; 2025</BodyText>
        </div>
      </GlassCard>
    </div>
  );
};
