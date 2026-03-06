import React from 'react';
import { Outlet } from 'react-router-dom';

export const AuthLayout: React.FC = () => {
  return (
    <div className="flex min-h-screen items-center justify-center p-4 bg-transparent relative z-10 w-full">
      <Outlet />
    </div>
  );
};
