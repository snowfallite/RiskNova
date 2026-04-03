import React from 'react';

interface State { hasError: boolean; message: string }

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  State
> {
  state: State = { hasError: false, message: '' };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex items-center justify-center h-full p-8">
          <div className="glass-card rounded-[20px] p-8 max-w-md text-center">
            <p className="text-[#FF3B30] font-semibold mb-2">Что-то пошло не так</p>
            <p className="text-[#666] text-sm">{this.state.message}</p>
            <button
              onClick={() => window.location.reload()}
              className="mt-4 glass-button px-4 py-2 rounded-xl text-sm font-medium"
            >
              Перезагрузить
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
