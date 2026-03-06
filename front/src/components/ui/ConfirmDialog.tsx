import React from 'react';
import { Modal } from './Modal';
import { GlassButton } from '../GlassComponents';

interface ConfirmDialogProps {
  isOpen: boolean;
  title: string;
  message: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({ isOpen, title, message, onConfirm, onCancel }) => {
  return (
    <Modal isOpen={isOpen} onClose={onCancel} title={title} className="max-w-sm">
      <div className="text-white/70 mb-6">{message}</div>
      <div className="flex justify-end gap-3">
        <GlassButton variant="ghost" onClick={onCancel}>Cancel</GlassButton>
        <GlassButton variant="primary" onClick={onConfirm} className="bg-red-500/20 text-red-400 border-red-500/50 hover:bg-red-500/30">Confirm</GlassButton>
      </div>
    </Modal>
  );
};
