import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import { GlassCard, GlassInput, GlassButton } from '../components/GlassComponents';
import { Bot, Send, Plus, MessageSquare, Trash2, Edit2 } from 'lucide-react';
import Markdown from 'react-markdown';
import { cn } from '../utils/cn';
import { Chat, ChatMessage } from '../types';
import { useAuthStore } from '../store/auth';

export const AIAgent: React.FC = () => {
  const queryClient = useQueryClient();
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isGenerating, setIsGenerating] = useState(false);
  const [streamContent, setStreamContent] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const accessToken = useAuthStore((s) => s.accessToken);

  const { data: chatsResponse } = useQuery({
    queryKey: ['ai', 'chats'],
    queryFn: () => apiClient.get('/ai/chats').then(res => res.data),
  });

  const chats: Chat[] = chatsResponse?.data || [];

  const createChatMutation = useMutation({
    mutationFn: (title: string) => apiClient.post('/ai/chats', { title }).then(res => res.data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ai', 'chats'] }),
  });

  const deleteChatMutation = useMutation({
    mutationFn: (chatId: string) => apiClient.delete(`/ai/chats/${chatId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ai', 'chats'] });
      if (activeChatId) {
        setActiveChatId(null);
        setMessages([]);
      }
    },
  });

  const loadChatMessages = useCallback(async (chatId: string) => {
    try {
      const { data } = await apiClient.get(`/ai/chats/${chatId}`);
      setMessages(data.data.messages || []);
    } catch {
      setMessages([]);
    }
  }, []);

  useEffect(() => {
    if (activeChatId) {
      loadChatMessages(activeChatId);
    }
  }, [activeChatId, loadChatMessages]);

  const handleSend = async () => {
    if (!input.trim()) return;

    let currentChatId = activeChatId;
    if (!currentChatId) {
      const preview = input.slice(0, 40);
      const newChat = await createChatMutation.mutateAsync(preview);
      currentChatId = newChat.data.id;
      setActiveChatId(currentChatId);
    }

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      chat_id: currentChatId!,
      role: 'user',
      content: input,
      created_at: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMsg]);
    const userInput = input;
    setInput('');
    setIsGenerating(true);
    setStreamContent('');

    try {
      const response = await fetch(`/api/v1/ai/chats/${currentChatId}/messages`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${accessToken}`,
        },
        body: JSON.stringify({ content: userInput }),
      });

      if (!response.body) throw new Error('No response body');

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const payload = line.slice(6).trim();
          if (payload === '[DONE]') continue;

          try {
            const parsed = JSON.parse(payload);
            if (parsed.content) {
              accumulated += parsed.content;
              setStreamContent(accumulated);
            }
            if (parsed.done) {
              const aiMsg: ChatMessage = {
                id: (Date.now() + 1).toString(),
                chat_id: currentChatId!,
                role: 'assistant',
                content: accumulated,
                created_at: new Date().toISOString(),
              };
              setMessages(prev => [...prev, aiMsg]);
              setStreamContent('');
            }
          } catch {}
        }
      }
    } catch (err: any) {
      const errorMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        chat_id: currentChatId!,
        role: 'assistant',
        content: `Error: ${err.message}`,
        created_at: new Date().toISOString(),
      };
      setMessages(prev => [...prev, errorMsg]);
      setStreamContent('');
    } finally {
      setIsGenerating(false);
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isGenerating, streamContent]);

  return (
    <div className="flex h-[calc(100vh-8rem)] gap-6">
      <GlassCard className="w-64 flex-shrink-0 flex flex-col overflow-hidden hidden md:flex">
        <div className="p-4 border-b border-white/10">
          <GlassButton 
            className="w-full justify-center bg-white/5 hover:bg-white/10"
            onClick={() => { setActiveChatId(null); setMessages([]); }}
          >
            <Plus size={16} className="mr-2" />
            New Chat
          </GlassButton>
        </div>
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {chats.map((chat) => (
            <div 
              key={chat.id}
              onClick={() => setActiveChatId(chat.id)}
              className={cn(
                "p-3 rounded-xl cursor-pointer transition-colors group relative",
                activeChatId === chat.id ? "bg-white/10" : "hover:bg-white/5"
              )}
            >
              <div className="flex items-center gap-3">
                <MessageSquare size={16} className="text-white/50" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-white truncate">{chat.title}</div>
                  <div className="text-xs text-white/40 truncate">
                    {new Date(chat.created_at).toLocaleDateString()}
                  </div>
                </div>
              </div>
              <div className="absolute right-2 top-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 flex gap-1">
                <button 
                  className="p-1 text-red-400/50 hover:text-red-400 bg-black/50 rounded"
                  onClick={(e) => { e.stopPropagation(); deleteChatMutation.mutate(chat.id); }}
                >
                  <Trash2 size={12} />
                </button>
              </div>
            </div>
          ))}
        </div>
      </GlassCard>

      <GlassCard className="flex-1 flex flex-col overflow-hidden relative">
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 && !streamContent ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-[#D4FF00] to-[#0A84FF] flex items-center justify-center shadow-[0_0_30px_rgba(212,255,0,0.2)] mb-6">
                <Bot size={32} className="text-black" />
              </div>
              <h2 className="text-2xl font-light text-white mb-2">RiskNova AI</h2>
              <p className="text-white/50 max-w-md">
                Ask me to analyze portfolios, compare issuers, or generate market reports.
              </p>
            </div>
          ) : (
            <>
              {messages.map((msg) => (
                <div key={msg.id} className={cn("flex gap-4 max-w-3xl", msg.role === 'user' ? "ml-auto flex-row-reverse" : "")}>
                  <div className={cn(
                    "w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0",
                    msg.role === 'user' ? "bg-white/10" : "bg-gradient-to-br from-[#D4FF00] to-[#0A84FF]"
                  )}>
                    {msg.role === 'user' ? <span className="text-xs">U</span> : <Bot size={16} className="text-black" />}
                  </div>
                  <div className={cn(
                    "p-4 rounded-2xl",
                    msg.role === 'user' ? "bg-white/10 text-white" : "bg-white/5 border border-white/10 text-white/90"
                  )}>
                    {msg.role === 'assistant' ? (
                      <div className="markdown-body prose prose-invert prose-sm max-w-none">
                        <Markdown>{msg.content}</Markdown>
                      </div>
                    ) : (
                      <div className="text-sm">{msg.content}</div>
                    )}
                  </div>
                </div>
              ))}
              {streamContent && (
                <div className="flex gap-4 max-w-3xl">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#D4FF00] to-[#0A84FF] flex items-center justify-center flex-shrink-0">
                    <Bot size={16} className="text-black" />
                  </div>
                  <div className="p-4 rounded-2xl bg-white/5 border border-white/10 text-white/90">
                    <div className="markdown-body prose prose-invert prose-sm max-w-none">
                      <Markdown>{streamContent}</Markdown>
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
          {isGenerating && !streamContent && (
            <div className="flex gap-4 max-w-3xl">
              <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#D4FF00] to-[#0A84FF] flex items-center justify-center flex-shrink-0">
                <Bot size={16} className="text-black" />
              </div>
              <div className="p-4 rounded-2xl bg-white/5 border border-white/10 flex items-center gap-2">
                <div className="w-2 h-2 bg-[#D4FF00] rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                <div className="w-2 h-2 bg-[#D4FF00] rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                <div className="w-2 h-2 bg-[#D4FF00] rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
        
        <div className="p-4 border-t border-white/10 bg-[#0a0a0a]/50 backdrop-blur-md">
          <div className="relative max-w-4xl mx-auto">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder="Ask anything..."
              className="w-full bg-white/5 border border-white/10 rounded-2xl py-4 pl-4 pr-14 text-white placeholder:text-white/30 focus:outline-none focus:border-[#D4FF00]/50 focus:ring-1 focus:ring-[#D4FF00]/50 resize-none h-14"
              rows={1}
            />
            <button 
              onClick={handleSend}
              disabled={!input.trim() || isGenerating}
              className="absolute right-2 top-2 bottom-2 w-10 bg-[#D4FF00] rounded-xl flex items-center justify-center text-black hover:bg-[#b8e600] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      </GlassCard>
    </div>
  );
};
