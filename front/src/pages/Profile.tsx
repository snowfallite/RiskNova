import React from 'react';
import { useAuthStore } from '../store/auth';
import { PageHeader } from '../components/ui/PageHeader';
import { GlassCard, GlassInput, GlassButton } from '../components/GlassComponents';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { apiClient } from '../api/client';

const profileSchema = z.object({
  first_name: z.string().min(2, 'First name is required'),
  last_name: z.string().min(2, 'Last name is required'),
  email: z.string().email('Invalid email address'),
});

const passwordSchema = z.object({
  current_password: z.string().min(6, 'Current password is required'),
  new_password: z.string().min(6, 'New password must be at least 6 characters'),
  confirm_password: z.string().min(6, 'Confirm password is required'),
}).refine((data) => data.new_password === data.confirm_password, {
  message: "Passwords don't match",
  path: ["confirm_password"],
});

export const Profile: React.FC = () => {
  const { user } = useAuthStore();

  const {
    register: registerProfile,
    handleSubmit: handleProfileSubmit,
    formState: { errors: profileErrors, isSubmitting: isProfileSubmitting },
  } = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
      email: user?.email || '',
    },
  });

  const {
    register: registerPassword,
    handleSubmit: handlePasswordSubmit,
    formState: { errors: passwordErrors, isSubmitting: isPasswordSubmitting },
    reset: resetPassword,
  } = useForm({
    resolver: zodResolver(passwordSchema),
  });

  const onProfileSubmit = async (data: any) => {
    try {
      await apiClient.put('/auth/me', data);
      // Update store
    } catch (error) {
      console.error(error);
    }
  };

  const onPasswordSubmit = async (data: any) => {
    try {
      await apiClient.post('/auth/change-password', data);
      resetPassword();
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <PageHeader title="Profile Settings" />
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <GlassCard className="p-6">
          <h2 className="text-xl font-medium text-white mb-6">Personal Information</h2>
          <form onSubmit={handleProfileSubmit(onProfileSubmit)} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-white/70 mb-2">First Name</label>
              <GlassInput {...registerProfile('first_name')} className="w-full" />
              {profileErrors.first_name && <p className="text-red-400 text-xs mt-1">{profileErrors.first_name.message as string}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-white/70 mb-2">Last Name</label>
              <GlassInput {...registerProfile('last_name')} className="w-full" />
              {profileErrors.last_name && <p className="text-red-400 text-xs mt-1">{profileErrors.last_name.message as string}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-white/70 mb-2">Email</label>
              <GlassInput {...registerProfile('email')} type="email" className="w-full" />
              {profileErrors.email && <p className="text-red-400 text-xs mt-1">{profileErrors.email.message as string}</p>}
            </div>
            <div className="pt-4">
              <GlassButton type="submit" disabled={isProfileSubmitting} className="w-full justify-center bg-white/10 hover:bg-white/20">
                {isProfileSubmitting ? 'Saving...' : 'Save Changes'}
              </GlassButton>
            </div>
          </form>
        </GlassCard>

        <GlassCard className="p-6">
          <h2 className="text-xl font-medium text-white mb-6">Change Password</h2>
          <form onSubmit={handlePasswordSubmit(onPasswordSubmit)} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-white/70 mb-2">Current Password</label>
              <GlassInput {...registerPassword('current_password')} type="password" className="w-full" />
              {passwordErrors.current_password && <p className="text-red-400 text-xs mt-1">{passwordErrors.current_password.message as string}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-white/70 mb-2">New Password</label>
              <GlassInput {...registerPassword('new_password')} type="password" className="w-full" />
              {passwordErrors.new_password && <p className="text-red-400 text-xs mt-1">{passwordErrors.new_password.message as string}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium text-white/70 mb-2">Confirm Password</label>
              <GlassInput {...registerPassword('confirm_password')} type="password" className="w-full" />
              {passwordErrors.confirm_password && <p className="text-red-400 text-xs mt-1">{passwordErrors.confirm_password.message as string}</p>}
            </div>
            <div className="pt-4">
              <GlassButton type="submit" disabled={isPasswordSubmitting} className="w-full justify-center bg-white/10 hover:bg-white/20 text-red-400 border-red-500/20">
                {isPasswordSubmitting ? 'Updating...' : 'Update Password'}
              </GlassButton>
            </div>
          </form>
        </GlassCard>
      </div>
    </div>
  );
};
