import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { Modal } from './Modal';

interface ConfirmDialogProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  message: string;
  confirmLabel?: string;
  danger?: boolean;
  isLoading?: boolean;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  isOpen,
  onClose,
  onConfirm,
  title,
  message,
  confirmLabel = 'Подтвердить',
  danger = false,
  isLoading = false,
}) => (
  <Modal isOpen={isOpen} onClose={onClose} title={title} maxWidth="max-w-sm">
    <div className="flex items-start gap-3 mb-5">
      <AlertTriangle
        size={20}
        className={danger ? 'text-[#FF3B30] mt-0.5' : 'text-[#FF9500] mt-0.5'}
      />
      <p className="text-[#666666] text-sm">{message}</p>
    </div>
    <div className="flex gap-3 justify-end">
      <button
        onClick={onClose}
        className="px-4 py-2 rounded-xl text-sm font-medium text-[#666] bg-[#666]/10 hover:bg-[#666]/20 transition-colors"
        disabled={isLoading}
      >
        Отмена
      </button>
      <button
        onClick={onConfirm}
        disabled={isLoading}
        className={`px-4 py-2 rounded-xl text-sm font-medium text-white transition-colors ${
          danger
            ? 'bg-[#FF3B30] hover:bg-[#FF3B30]/80'
            : 'bg-[#007AFF] hover:bg-[#007AFF]/80'
        }`}
      >
        {isLoading ? 'Загрузка...' : confirmLabel}
      </button>
    </div>
  </Modal>
);
