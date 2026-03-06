import React, { useState } from 'react';
import { GlassCard, GlassButton, GlassInput, DisplayText, BodyText } from './GlassComponents';
import { Lock } from 'lucide-react';

interface AuthProps {
  onLogin: () => void;
}

export const LoginScreen: React.FC<AuthProps> = ({ onLogin }) => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (username === 'admin' && password === 'admin') {
      onLogin();
    } else {
      setError('Invalid credentials');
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

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-white/50 ml-1">Username</label>
            <GlassInput 
              type="text" 
              placeholder="admin"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs uppercase tracking-widest text-white/50 ml-1">Password</label>
            <GlassInput 
              type="password" 
              placeholder="•••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-200 text-sm text-center">
              {error}
            </div>
          )}

          <GlassButton type="submit" variant="primary" className="w-full mt-4">
            Authenticate
          </GlassButton>
        </form>

        <div className="mt-8 text-center">
            <BodyText className="text-xs">Lumina Finance &copy; 2024</BodyText>
        </div>
      </GlassCard>
    </div>
  );
};