import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { Plus, Trash2, Pencil, Send, Bot, User, MessageSquare, Loader2, Globe, TrendingUp, BarChart2, Search, BriefcaseBusiness, Calculator } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { GlassCard } from '../components/GlassCard';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { Spinner } from '../components/ui/Spinner';
import { aiApi } from '../api/ai.api';
import type { AiStreamEvent } from '../api/ai.api';
import { formatDateTime } from '../utils/formatters';
import type { AiSession, AiMessage } from '../types';

const TOOL_META: Record<string, { label: string; icon: React.ElementType }> = {
  search_web:                  { label: 'Ищу в интернете',               icon: Globe },
  get_instrument_price:        { label: 'Запрашиваю котировки с биржи',   icon: TrendingUp },
  get_instrument_fundamentals: { label: 'Получаю фундаментальные данные', icon: BarChart2 },
  search_instruments:          { label: 'Ищу инструменты',                icon: Search },
  get_portfolio_analytics:     { label: 'Анализирую портфель',            icon: BriefcaseBusiness },
  calculate_metrics:           { label: 'Вычисляю метрики',               icon: Calculator },
  list_client_portfolios:      { label: 'Ищу портфели клиента',           icon: BriefcaseBusiness },
};

export const AIAgentPage: React.FC = () => {
  const qc = useQueryClient();
  const [searchParams] = useSearchParams();
  const sessionParam = searchParams.get('session');

  const [activeSession, setActiveSession] = useState<AiSession | null>(null);
  const [inputText, setInputText] = useState('');
  const [sending, setSending] = useState(false);
  const [pendingMessage, setPendingMessage] = useState<string | null>(null);
  const [activeTool, setActiveTool] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<AiSession | null>(null);
  const [editingTitleId, setEditingTitleId] = useState<number | null>(null);
  const [titleInput, setTitleInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const autoSentRef = useRef(false);

  // Sessions
  const { data: sessions, isLoading: sessionsLoading } = useQuery({
    queryKey: ['ai-sessions'],
    queryFn: () => aiApi.listSessions(),
    staleTime: 30_000,
  });

  // Messages for active session
  const { data: messages, isLoading: messagesLoading } = useQuery({
    queryKey: ['ai-messages', activeSession?.id],
    queryFn: () => aiApi.getMessages(activeSession!.id),
    enabled: !!activeSession,
    staleTime: 5_000,
  });

  // Auto-open session from URL param
  useEffect(() => {
    if (sessionParam && sessions) {
      const s = sessions.find((s) => s.id === parseInt(sessionParam));
      if (s) setActiveSession(s);
    }
  }, [sessionParam, sessions]);

  const createSessionMutation = useMutation({
    mutationFn: () => aiApi.createSession({ context_type: 'general' }),
    onSuccess: (session) => {
      qc.invalidateQueries({ queryKey: ['ai-sessions'] });
      setActiveSession(session);
    },
  });

  const deleteSessionMutation = useMutation({
    mutationFn: (id: number) => aiApi.deleteSession(id),
    onSuccess: (_, id) => {
      qc.invalidateQueries({ queryKey: ['ai-sessions'] });
      if (activeSession?.id === id) setActiveSession(null);
      setDeleteTarget(null);
    },
  });

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, pendingMessage, sending]);

  const streamWithText = useCallback(async (text: string) => {
    if (!activeSession || sending) return;
    setSending(true);
    setPendingMessage(text);
    setActiveTool(null);
    try {
      await aiApi.streamMessage(activeSession.id, text, (event: AiStreamEvent) => {
        if (event.type === 'tool_start') {
          setActiveTool(event.tool);
        } else if (event.type === 'tool_end') {
          setActiveTool(null);
        } else if (event.type === 'message') {
          qc.invalidateQueries({ queryKey: ['ai-messages', activeSession.id] });
          qc.invalidateQueries({ queryKey: ['ai-sessions'] });
        } else if (event.type === 'title_update') {
          qc.invalidateQueries({ queryKey: ['ai-sessions'] });
          setActiveSession((prev) => prev ? { ...prev, title: event.title } : prev);
        }
      });
    } catch { /* stream errors are non-fatal */ } finally {
      setSending(false);
      setPendingMessage(null);
      setActiveTool(null);
    }
  }, [activeSession, sending, qc]);

  const sendMessage = useCallback(async () => {
    const text = inputText.trim();
    if (!text || !activeSession || sending) return;
    setInputText('');
    await streamWithText(text);
  }, [inputText, activeSession, sending, streamWithText]);

  // Auto-send message passed via ?q= URL param (from instrument/portfolio analysis button)
  const autoSendParam = searchParams.get('q');
  useEffect(() => {
    if (
      autoSendParam &&
      activeSession &&
      messages !== undefined &&
      messages.length === 0 &&
      !sending &&
      !autoSentRef.current
    ) {
      autoSentRef.current = true;
      streamWithText(autoSendParam);
    }
  }, [autoSendParam, activeSession, messages, sending, streamWithText]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const sessionTitle = (s: AiSession) => s.title ?? `Сессия #${s.id}`;

  return (
    <div className="h-[calc(100vh-0px)] flex" style={{ height: 'calc(100vh - 0px)' }}>
      {/* Sessions sidebar */}
      <div className="w-72 flex-shrink-0 glass-sidebar border-r border-white/20 flex flex-col h-full">
        <div className="px-4 pt-8 pb-4 border-b border-white/20">
          <h2 className="text-lg font-bold text-[#1A1A1A] mb-4">AI Агент</h2>
          <button
            onClick={() => createSessionMutation.mutate()}
            disabled={createSessionMutation.isPending}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-[#007AFF] text-white rounded-[12px] text-sm font-semibold hover:bg-[#0066DD] transition-colors"
          >
            <Plus size={16} />
            Новая сессия
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-3 space-y-1">
          {sessionsLoading ? (
            <div className="flex justify-center py-8"><Spinner /></div>
          ) : !sessions?.length ? (
            <p className="text-sm text-[#999] text-center py-8">Нет сессий</p>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => { if (editingTitleId !== s.id) setActiveSession(s); }}
                className={`flex items-center justify-between px-3 py-2.5 rounded-[12px] cursor-pointer group transition-colors ${
                  activeSession?.id === s.id
                    ? 'bg-[#007AFF]/15 text-[#007AFF]'
                    : 'hover:bg-white/40 text-[#1A1A1A]'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0 flex-1">
                  <MessageSquare size={15} className="flex-shrink-0" />
                  {editingTitleId === s.id ? (
                    <input
                      autoFocus
                      className="text-sm font-medium bg-white/70 border border-[#007AFF]/40 rounded px-1.5 py-0.5 flex-1 min-w-0 outline-none text-[#1A1A1A]"
                      value={titleInput}
                      onChange={(e) => setTitleInput(e.target.value)}
                      onClick={(e) => e.stopPropagation()}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          const newTitle = titleInput.trim() || sessionTitle(s);
                          aiApi.updateSession(s.id, { title: newTitle }).then(() => {
                            qc.invalidateQueries({ queryKey: ['ai-sessions'] });
                            if (activeSession?.id === s.id) {
                              setActiveSession({ ...s, title: newTitle });
                            }
                          }).catch(() => {});
                          setEditingTitleId(null);
                        } else if (e.key === 'Escape') {
                          setEditingTitleId(null);
                        }
                      }}
                      onBlur={() => {
                        const newTitle = titleInput.trim() || sessionTitle(s);
                        aiApi.updateSession(s.id, { title: newTitle }).then(() => {
                          qc.invalidateQueries({ queryKey: ['ai-sessions'] });
                          if (activeSession?.id === s.id) {
                            setActiveSession({ ...s, title: newTitle });
                          }
                        }).catch(() => {});
                        setEditingTitleId(null);
                      }}
                    />
                  ) : (
                    <span className="text-sm font-medium truncate">{sessionTitle(s)}</span>
                  )}
                </div>
                {editingTitleId !== s.id && (
                  <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-all flex-shrink-0">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setTitleInput(sessionTitle(s));
                        setEditingTitleId(s.id);
                      }}
                      className="p-1 rounded hover:bg-[#007AFF]/10 text-[#007AFF] transition-colors"
                    >
                      <Pencil size={12} />
                    </button>
                    <button
                      onClick={(e) => { e.stopPropagation(); setDeleteTarget(s); }}
                      className="p-1 rounded hover:bg-[#FF3B30]/10 text-[#FF3B30] transition-colors"
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* Chat area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {!activeSession ? (
          <div className="flex-1 flex flex-col items-center justify-center text-center p-8">
            <div className="w-20 h-20 rounded-full bg-[#007AFF]/10 flex items-center justify-center mb-5">
              <Bot size={36} className="text-[#007AFF]" />
            </div>
            <h3 className="text-xl font-semibold text-[#1A1A1A] mb-2">RiskNova AI Агент</h3>
            <p className="text-[#666] mb-6 max-w-sm">
              Задавайте вопросы об инструментах, портфелях и рынке. Создайте новую сессию, чтобы начать.
            </p>
            <button
              onClick={() => createSessionMutation.mutate()}
              className="flex items-center gap-2 px-6 py-3 bg-[#007AFF] text-white rounded-[14px] font-semibold hover:bg-[#0066DD] transition-colors"
            >
              <Plus size={18} /> Начать диалог
            </button>
          </div>
        ) : (
          <>
            {/* Chat header */}
            <div className="px-6 py-4 border-b border-white/20 bg-white/20 flex items-center gap-3">
              <div className="w-8 h-8 rounded-full bg-[#007AFF]/15 flex items-center justify-center">
                <Bot size={16} className="text-[#007AFF]" />
              </div>
              <div>
                <p className="text-sm font-semibold text-[#1A1A1A]">{sessionTitle(activeSession)}</p>
                <p className="text-xs text-[#666]">RiskNova AI</p>
              </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
              {messagesLoading ? (
                <div className="flex justify-center py-8"><Spinner size="lg" /></div>
              ) : !messages?.length && !pendingMessage ? (
                <div className="flex flex-col items-center justify-center h-full text-center">
                  <Bot size={32} className="text-[#007AFF]/40 mb-3" />
                  <p className="text-sm text-[#666]">Начните диалог — задайте вопрос о рынке или портфеле</p>
                </div>
              ) : (
                messages?.map((msg) => <ChatMessage key={msg.id} message={msg} />)
              )}

              {pendingMessage && (
                <div className="flex items-start gap-3 flex-row-reverse">
                  <div className="w-8 h-8 rounded-full bg-[#007AFF]/15 flex items-center justify-center flex-shrink-0">
                    <User size={15} className="text-[#007AFF]" />
                  </div>
                  <div className="max-w-[75%] flex flex-col gap-1 items-end">
                    <div className="rounded-[16px] rounded-tr-[4px] px-4 py-3 bg-[#007AFF]">
                      <p className="text-sm text-white whitespace-pre-wrap font-sans leading-relaxed">{pendingMessage}</p>
                    </div>
                  </div>
                </div>
              )}

              {sending && (
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-full bg-[#007AFF]/15 flex items-center justify-center flex-shrink-0">
                    <Bot size={16} className="text-[#007AFF]" />
                  </div>
                  <div className="rounded-[16px] rounded-tl-[4px] px-4 py-3 bg-white/60 border border-white/40 flex items-center gap-2.5">
                    <Loader2 size={15} className="text-[#007AFF] animate-spin flex-shrink-0" />
                    {activeTool && TOOL_META[activeTool] ? (
                      <>
                        {React.createElement(TOOL_META[activeTool].icon, { size: 14, className: 'text-[#007AFF] flex-shrink-0' })}
                        <span className="text-sm text-[#555]">{TOOL_META[activeTool].label}...</span>
                      </>
                    ) : (
                      <span className="text-sm text-[#555]">Думаю...</span>
                    )}
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div className="px-6 py-4 border-t border-white/20 bg-white/10">
              <div className="flex items-end gap-3">
                <textarea
                  ref={textareaRef}
                  className="glass-input flex-1 px-4 py-3 rounded-[14px] text-sm resize-none max-h-32 min-h-[48px]"
                  placeholder="Напишите сообщение... (Enter — отправить, Shift+Enter — новая строка)"
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  onKeyDown={handleKeyDown}
                  rows={1}
                  disabled={sending}
                />
                <button
                  onClick={sendMessage}
                  disabled={!inputText.trim() || sending}
                  className="w-12 h-12 bg-[#007AFF] text-white rounded-[14px] flex items-center justify-center hover:bg-[#0066DD] transition-colors disabled:opacity-40 flex-shrink-0"
                >
                  {sending ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
                </button>
              </div>
            </div>
          </>
        )}
      </div>

      {/* Delete session confirm */}
      <ConfirmDialog
        isOpen={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteSessionMutation.mutate(deleteTarget.id)}
        title="Удалить сессию"
        message={`Удалить сессию "${deleteTarget ? sessionTitle(deleteTarget) : ''}"? Все сообщения будут потеряны.`}
        confirmLabel="Удалить"
        danger
        isLoading={deleteSessionMutation.isPending}
      />
    </div>
  );
};

// ── Markdown renderer for assistant messages ──────────────────
const MarkdownContent: React.FC<{ content: string }> = ({ content }) => (
  <ReactMarkdown
    remarkPlugins={[remarkGfm]}
    components={{
      // Headings
      h1: ({ children }) => <h1 className="text-base font-bold text-[#1A1A1A] mt-3 mb-1 first:mt-0">{children}</h1>,
      h2: ({ children }) => <h2 className="text-sm font-bold text-[#1A1A1A] mt-3 mb-1 first:mt-0">{children}</h2>,
      h3: ({ children }) => <h3 className="text-sm font-semibold text-[#1A1A1A] mt-2 mb-0.5 first:mt-0">{children}</h3>,
      // Paragraph
      p: ({ children }) => <p className="text-sm text-[#1A1A1A] leading-relaxed mb-2 last:mb-0">{children}</p>,
      // Lists
      ul: ({ children }) => <ul className="list-disc list-inside space-y-0.5 mb-2 text-sm text-[#1A1A1A]">{children}</ul>,
      ol: ({ children }) => <ol className="list-decimal list-inside space-y-0.5 mb-2 text-sm text-[#1A1A1A]">{children}</ol>,
      li: ({ children }) => <li className="leading-relaxed">{children}</li>,
      // Code
      code: ({ className, children, ...props }) => {
        const isBlock = className?.includes('language-');
        return isBlock ? (
          <code className="block bg-[#1A1A1A]/8 rounded-[8px] px-3 py-2 text-xs font-mono text-[#1A1A1A] overflow-x-auto whitespace-pre my-2" {...props}>
            {children}
          </code>
        ) : (
          <code className="bg-[#007AFF]/10 rounded px-1.5 py-0.5 text-xs font-mono text-[#007AFF]" {...props}>
            {children}
          </code>
        );
      },
      pre: ({ children }) => <pre className="overflow-x-auto my-2">{children}</pre>,
      // Blockquote
      blockquote: ({ children }) => (
        <blockquote className="border-l-2 border-[#007AFF]/40 pl-3 my-2 text-[#666] italic">
          {children}
        </blockquote>
      ),
      // Table
      table: ({ children }) => (
        <div className="overflow-x-auto my-2">
          <table className="w-full text-xs border-collapse">{children}</table>
        </div>
      ),
      thead: ({ children }) => <thead className="bg-[#007AFF]/8">{children}</thead>,
      th: ({ children }) => <th className="px-2 py-1.5 text-left font-semibold text-[#1A1A1A] border border-white/30">{children}</th>,
      td: ({ children }) => <td className="px-2 py-1.5 text-[#333] border border-white/20">{children}</td>,
      // Horizontal rule
      hr: () => <hr className="border-white/30 my-3" />,
      // Bold / Italic
      strong: ({ children }) => <strong className="font-semibold text-[#1A1A1A]">{children}</strong>,
      em: ({ children }) => <em className="italic text-[#444]">{children}</em>,
      // Links
      a: ({ href, children }) => (
        <a href={href} target="_blank" rel="noopener noreferrer" className="text-[#007AFF] underline underline-offset-2 hover:opacity-70 transition-opacity">
          {children}
        </a>
      ),
    }}
  >
    {content}
  </ReactMarkdown>
);

// ── Message bubble ────────────────────────────────────────────
const ChatMessage: React.FC<{ message: AiMessage }> = ({ message }) => {
  const isUser = message.role === 'user';
  if (message.role === 'system') return null;
  return (
    <div className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 bg-[#007AFF]/15">
        {isUser ? <User size={15} className="text-[#007AFF]" /> : <Bot size={15} className="text-[#007AFF]" />}
      </div>
      <div className={`max-w-[75%] flex flex-col gap-1 ${isUser ? 'items-end' : 'items-start'}`}>
        {isUser ? (
          <div className="rounded-[16px] rounded-tr-[4px] px-4 py-3 bg-[#007AFF]">
            <p className="text-sm text-white whitespace-pre-wrap font-sans leading-relaxed">{message.content}</p>
          </div>
        ) : (
          <div className="rounded-[16px] rounded-tl-[4px] px-4 py-3 bg-white/60 border border-white/40">
            <MarkdownContent content={message.content} />
          </div>
        )}
        <p className="text-xs text-[#999] px-1">{formatDateTime(message.created_date)}</p>
        {message.tokens_used && (
          <p className="text-xs text-[#999] px-1">{message.tokens_used} токенов</p>
        )}
      </div>
    </div>
  );
};
