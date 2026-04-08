import React, { useState, useRef } from 'react';
import { TOKEN_KEY } from '../api/client';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '../store/auth.store';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Search, Building2, FileText, X, ExternalLink,
  Trash2, CheckCircle2, Loader2, AlertCircle,
  Download, ChevronRight, Sparkles,
} from 'lucide-react';
import { Spinner } from '../components/ui/Spinner';
import { disclosureApi } from '../api/disclosure.api';
import type { DisclosureCompany, DisclosureDocument, CrawlEvent } from '../types';

const DOC_TYPE_LABEL: Record<number, string> = { 2: 'Годовой', 3: 'РСБУ', 4: 'МСФО' };
const DOC_TYPE_COLOR: Record<number, string> = {
  2: 'bg-[#FF9500]/10 text-[#FF9500]',
  3: 'bg-[#34C759]/10 text-[#34C759]',
  4: 'bg-[#007AFF]/10 text-[#007AFF]',
};

const STEPS = [
  { key: 'searching',   label: 'Поиск' },
  { key: 'found',       label: 'Найдено' },
  { key: 'listing',     label: 'Список' },
  { key: 'downloading', label: 'Загрузка' },
  { key: 'extracting',  label: 'Извлечение' },
  { key: 'done',        label: 'Готово' },
];

// ── Markdown renderer ─────────────────────────────────────────
const MarkdownContent: React.FC<{ text: string }> = ({ text }) => (
  <ReactMarkdown
    remarkPlugins={[remarkGfm]}
    components={{
      h1: ({ children }) => <h1 className="text-xl font-bold text-[#1A1A1A] mt-6 mb-2 pb-1 border-b border-[#eee]">{children}</h1>,
      h2: ({ children }) => <h2 className="text-lg font-bold text-[#1A1A1A] mt-5 mb-2">{children}</h2>,
      h3: ({ children }) => <h3 className="text-base font-semibold text-[#1A1A1A] mt-4 mb-1">{children}</h3>,
      h4: ({ children }) => <h4 className="text-sm font-semibold text-[#333] mt-3 mb-1">{children}</h4>,
      p: ({ children }) => <p className="text-sm text-[#333] leading-relaxed mb-3">{children}</p>,
      strong: ({ children }) => <strong className="font-semibold text-[#1A1A1A]">{children}</strong>,
      em: ({ children }) => <em className="italic text-[#555]">{children}</em>,
      ul: ({ children }) => <ul className="list-disc list-inside text-sm text-[#333] mb-3 space-y-1 pl-2">{children}</ul>,
      ol: ({ children }) => <ol className="list-decimal list-inside text-sm text-[#333] mb-3 space-y-1 pl-2">{children}</ol>,
      li: ({ children }) => <li className="leading-relaxed">{children}</li>,
      blockquote: ({ children }) => (
        <blockquote className="border-l-2 border-[#007AFF]/30 pl-4 my-3 text-sm text-[#666] italic">
          {children}
        </blockquote>
      ),
      code: ({ children, className }) => {
        const isBlock = className?.includes('language-');
        return isBlock
          ? <code className="block bg-black/5 rounded-[8px] px-4 py-3 text-xs font-mono text-[#333] my-3 overflow-x-auto whitespace-pre">{children}</code>
          : <code className="bg-black/5 rounded px-1 py-0.5 text-xs font-mono text-[#d63384]">{children}</code>;
      },
      table: ({ children }) => (
        <div className="overflow-x-auto my-4">
          <table className="w-full text-xs border-collapse">{children}</table>
        </div>
      ),
      thead: ({ children }) => <thead className="bg-[#f0f4ff]">{children}</thead>,
      th: ({ children }) => <th className="px-3 py-2 text-left font-semibold text-[#555] border border-[#e0e8ff]">{children}</th>,
      td: ({ children }) => <td className="px-3 py-2 text-[#333] border border-[#eee]">{children}</td>,
      tr: ({ children }) => <tr className="hover:bg-[#f9fbff] transition-colors">{children}</tr>,
      hr: () => <hr className="my-4 border-[#eee]" />,
      a: ({ href, children }) => (
        <a href={href} target="_blank" rel="noopener noreferrer"
          className="text-[#007AFF] hover:underline">
          {children}
        </a>
      ),
    }}
  >
    {text}
  </ReactMarkdown>
);

// ── Document text overlay ─────────────────────────────────────
const DocTextOverlay: React.FC<{
  doc: DisclosureDocument;
  onClose: () => void;
  onTextUpdated: (docId: number, newText: string) => void;
}> = ({ doc, onClose, onTextUpdated }) => {
  const [reformatting, setReformatting] = useState(false);
  const [reformatStatus, setReformatStatus] = useState<string | null>(null);
  const [liveText, setLiveText] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const displayText = liveText ?? doc.text_content;

  const handleReformat = async () => {
    if (reformatting) return;
    setReformatting(true);
    setReformatStatus('Форматирую...');
    setLiveText('');
    abortRef.current = new AbortController();
    try {
      await disclosureApi.reformatStream(
        doc.id,
        (chunk) => setLiveText(prev => (prev ?? '') + chunk),
        (fullText) => {
          setLiveText(fullText);
          setReformatStatus('Готово');
          setReformatting(false);
          onTextUpdated(doc.id, fullText);
        },
        (msg) => {
          setReformatStatus(`Ошибка: ${msg}`);
          setLiveText(null);
          setReformatting(false);
        },
        abortRef.current.signal,
      );
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        setReformatStatus(`Ошибка: ${err.message}`);
        setLiveText(null);
      }
      setReformatting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-stretch justify-center bg-black/30 backdrop-blur-sm p-4 md:p-8">
      <div className="relative w-full max-w-3xl bg-white/90 backdrop-blur-xl rounded-[24px] shadow-2xl flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-start gap-3 px-6 py-4 border-b border-[#eee] flex-shrink-0">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${DOC_TYPE_COLOR[doc.doc_type] ?? 'bg-[#999]/10 text-[#666]'}`}>
                {DOC_TYPE_LABEL[doc.doc_type] ?? `Тип ${doc.doc_type}`}
              </span>
              {doc.year > 0 && <span className="text-xs text-[#888]">{doc.year}</span>}
            </div>
            <h2 className="text-base font-semibold text-[#1A1A1A] mt-1 leading-snug">{doc.title}</h2>
          </div>
          <div className="flex items-center gap-2 flex-shrink-0">
            {/* AI reformat button */}
            <button
              onClick={handleReformat}
              disabled={reformatting || !doc.text_content}
              title="Привести в читаемый вид с помощью AI"
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] text-xs font-medium transition-colors disabled:opacity-40 ${
                reformatStatus === 'Готово'
                  ? 'bg-[#34C759]/10 text-[#34C759]'
                  : 'bg-[#AF52DE]/10 text-[#AF52DE] hover:bg-[#AF52DE]/20'
              }`}
            >
              {reformatting
                ? <Loader2 size={12} className="animate-spin" />
                : <Sparkles size={12} />}
              {reformatting ? reformatStatus : reformatStatus === 'Готово' ? 'Готово' : 'ИИ формат'}
            </button>
            {doc.url && (
              <a
                href={doc.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-[#007AFF]/10 text-[#007AFF] text-xs font-medium hover:bg-[#007AFF]/20 transition-colors"
              >
                <Download size={12} />
                Скачать
              </a>
            )}
            <button
              onClick={onClose}
              className="p-2 rounded-[10px] bg-white/60 hover:bg-white/90 text-[#666] transition-colors"
            >
              <X size={15} />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-8 py-6">
          {displayText ? (
            <div className="max-w-none">
              <MarkdownContent text={displayText} />
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-40 text-[#999]">
              <FileText size={32} className="mb-3 text-[#ddd]" />
              <p className="text-sm">Текст документа не извлечён</p>
              <p className="text-xs mt-1">Повторно запустите загрузку отчётности</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

// ── Crawl progress ────────────────────────────────────────────
const CrawlProgress: React.FC<{ events: CrawlEvent[]; onReset: () => void }> = ({ events, onReset }) => {
  const last = events[events.length - 1];
  const isDone = last?.type === 'done';
  const isError = last?.type === 'error';
  const currentStep = last?.step ?? 'searching';
  const stepIdx = STEPS.findIndex(s => s.key === currentStep);
  const pct = last?.current && last?.total ? Math.round((last.current / last.total) * 100) : null;

  return (
    <div className="space-y-3">
      {/* Steps */}
      <div className="flex flex-wrap gap-1">
        {STEPS.map((s, i) => {
          const done = isDone || i < stepIdx;
          const active = !isDone && i === stepIdx;
          return (
            <span key={s.key} className={`flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium ${
              done   ? 'bg-[#34C759]/15 text-[#34C759]' :
              active ? 'bg-[#007AFF]/15 text-[#007AFF]' :
                       'bg-black/5 text-[#bbb]'
            }`}>
              {done   ? <CheckCircle2 size={10} /> :
               active ? <Loader2 size={10} className="animate-spin" /> : null}
              {s.label}
            </span>
          );
        })}
      </div>

      {/* Message */}
      <p className={`text-xs leading-relaxed ${isError ? 'text-[#FF3B30]' : 'text-[#555]'}`}>
        {last?.message ?? '...'}
      </p>

      {/* Progress bar */}
      {pct !== null && !isDone && !isError && (
        <div>
          <div className="h-1 bg-black/10 rounded-full overflow-hidden">
            <div className="h-full bg-[#007AFF] rounded-full transition-all duration-300" style={{ width: `${pct}%` }} />
          </div>
          <p className="text-[11px] text-[#aaa] mt-1">{last?.current} / {last?.total}</p>
        </div>
      )}

      {/* Done */}
      {isDone && (
        <div className="flex items-center gap-2 px-2.5 py-1.5 bg-[#34C759]/10 rounded-[8px]">
          <CheckCircle2 size={12} className="text-[#34C759]" />
          <span className="text-[11px] text-[#34C759]">Готово: {last.documents_found} документов</span>
        </div>
      )}

      {/* Warning */}
      {last?.warning && (
        <div className="flex items-start gap-1.5 px-2.5 py-1.5 bg-[#FF9500]/10 rounded-[8px]">
          <AlertCircle size={11} className="text-[#FF9500] mt-0.5 flex-shrink-0" />
          <span className="text-[11px] text-[#FF9500] leading-relaxed">{last.warning}</span>
        </div>
      )}

      {(isDone || isError) && (
        <button onClick={onReset} className="text-[11px] text-[#007AFF] hover:underline">
          Новый поиск
        </button>
      )}
    </div>
  );
};

// ── Left sidebar ──────────────────────────────────────────────
const LeftPanel: React.FC<{
  companies: DisclosureCompany[];
  loading: boolean;
  search: string;
  onSearch: (v: string) => void;
  selectedInn: string | null;
  onSelect: (inn: string) => void;
  onClearAll?: () => void;
}> = ({ companies, loading, search, onSearch, selectedInn, onSelect, onClearAll }) => {
  const qc = useQueryClient();
  const [crawlQuery, setCrawlQuery] = useState('');
  const [docTypes, setDocTypes] = useState<number[]>([3, 4]);
  const [crawlYears, setCrawlYears] = useState('');
  const [events, setEvents] = useState<CrawlEvent[]>([]);
  const [running, setRunning] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const toggleDt = (dt: number) =>
    setDocTypes(prev => prev.includes(dt) ? prev.filter(x => x !== dt) : [...prev, dt]);

  const handleStart = async () => {
    if (!crawlQuery.trim() || running) return;
    setEvents([]);
    setRunning(true);
    abortRef.current = new AbortController();
    const years = crawlYears.trim()
      ? crawlYears.split(/[,\s]+/).map(Number).filter(y => y > 2000 && y < 2030)
      : undefined;
    try {
      await disclosureApi.crawlStream(
        { query: crawlQuery.trim(), doc_types: docTypes, years: years?.length ? years : undefined },
        (event) => {
          setEvents(prev => [...prev, event]);
          if (event.type === 'done' && event.inn) {
            qc.invalidateQueries({ queryKey: ['disclosure-companies'] });
            qc.invalidateQueries({ queryKey: ['disclosure-docs', event.inn] });
            onSelect(event.inn);
          }
        },
        abortRef.current.signal,
      );
    } catch (err: any) {
      if (err.name !== 'AbortError')
        setEvents(prev => [...prev, { type: 'error', message: err.message || 'Ошибка' }]);
    } finally {
      setRunning(false);
    }
  };

  const isRunningOrDone = events.length > 0;
  const lastEvent = events[events.length - 1];
  const isDone = lastEvent?.type === 'done' || lastEvent?.type === 'error';

  return (
    <div className="flex flex-col h-full">
      {/* Crawl block — always visible */}
      <div className="flex-shrink-0 p-4 border-b border-white/30 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-[#1A1A1A]">Загрузка отчётности</h2>
          {onClearAll && (
            <button
              onClick={onClearAll}
              className="p-1.5 rounded-[8px] text-[#FF3B30]/60 hover:text-[#FF3B30] hover:bg-[#FF3B30]/10 transition-colors"
              title="Очистить всё"
            >
              <Trash2 size={13} />
            </button>
          )}
        </div>

        {!isRunningOrDone ? (
          <>
            <input
              className="glass-input w-full px-3 py-2 rounded-[11px] text-sm"
              placeholder="Компания или ИНН"
              value={crawlQuery}
              onChange={e => setCrawlQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleStart()}
              disabled={running}
            />
            <div className="flex gap-3">
              {([3, 4, 2] as const).map(dt => (
                <label key={dt} className="flex items-center gap-1.5 cursor-pointer">
                  <input type="checkbox" checked={docTypes.includes(dt)} onChange={() => toggleDt(dt)}
                    className="w-3 h-3 accent-[#007AFF]" />
                  <span className="text-[11px] text-[#666]">{DOC_TYPE_LABEL[dt]}</span>
                </label>
              ))}
            </div>
            <input
              className="glass-input w-full px-3 py-1.5 rounded-[11px] text-xs"
              placeholder="Годы: 2022, 2023, 2024"
              value={crawlYears}
              onChange={e => setCrawlYears(e.target.value)}
            />
            <button
              onClick={handleStart}
              disabled={!crawlQuery.trim()}
              className="w-full py-2 rounded-[11px] bg-[#007AFF] text-white text-sm font-medium disabled:opacity-40 hover:bg-[#0066DD] transition-colors"
            >
              Запустить
            </button>
          </>
        ) : (
          <CrawlProgress events={events} onReset={() => { setEvents([]); setCrawlQuery(''); }} />
        )}
      </div>

      {/* Search */}
      <div className="flex-shrink-0 px-3 py-3 border-b border-white/20">
        <div className="relative">
          <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[#bbb]" />
          <input
            className="glass-input w-full pl-8 pr-7 py-2 rounded-[10px] text-xs"
            placeholder="Поиск компании"
            value={search}
            onChange={e => onSearch(e.target.value)}
          />
          {search && (
            <button onClick={() => onSearch('')} className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#bbb]">
              <X size={11} />
            </button>
          )}
        </div>
      </div>

      {/* Company list */}
      <div className="flex-1 overflow-y-auto">
        {loading ? (
          <div className="flex justify-center py-8"><Spinner size="sm" /></div>
        ) : companies.length === 0 ? (
          <div className="flex flex-col items-center py-10 text-center px-4">
            <Building2 size={28} className="text-[#ddd] mb-2" />
            <p className="text-xs text-[#bbb]">{search ? 'Не найдено' : 'Нет данных'}</p>
          </div>
        ) : (
          <div className="p-2 space-y-1">
            {companies.map(c => (
              <button
                key={c.inn}
                onClick={() => onSelect(c.inn)}
                className={`w-full text-left px-3 py-2.5 rounded-[12px] transition-all group ${
                  selectedInn === c.inn
                    ? 'bg-[#007AFF]/10 border border-[#007AFF]/20'
                    : 'hover:bg-white/40 border border-transparent'
                }`}
              >
                <p className="text-xs font-medium text-[#1A1A1A] truncate leading-snug">{c.name}</p>
                <p className="text-[11px] text-[#aaa] font-mono mt-0.5">ИНН {c.inn}</p>
                {c.crawled_at && (
                  <p className="text-[10px] text-[#ccc] mt-0.5">
                    {new Date(c.crawled_at).toLocaleDateString('ru-RU')}
                  </p>
                )}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// ── Center: company detail ────────────────────────────────────
const CompanyDetail: React.FC<{
  company: DisclosureCompany;
  onDocClick: (doc: DisclosureDocument) => void;
}> = ({ company, onDocClick }) => {
  const { data: docs, isLoading } = useQuery({
    queryKey: ['disclosure-docs', company.inn],
    queryFn: () => disclosureApi.getDocuments(company.inn),
    staleTime: 300_000,
  });

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Company header */}
      <div className="flex-shrink-0 px-8 pt-8 pb-5 border-b border-white/30">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#1A1A1A] leading-tight">{company.name}</h1>
            <p className="text-sm text-[#888] font-mono mt-1">ИНН {company.inn}</p>
            {company.crawled_at && (
              <p className="text-xs text-[#bbb] mt-0.5">
                Обновлено: {new Date(company.crawled_at).toLocaleDateString('ru-RU')}
              </p>
            )}
          </div>
          {company.company_id && (
            <a
              href={`https://e-disclosure.ru/portal/company.aspx?id=${company.company_id}`}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-[10px] bg-white/50 hover:bg-white/80 text-[#007AFF] text-xs transition-colors flex-shrink-0"
            >
              <ExternalLink size={12} />
              e-disclosure.ru
            </a>
          )}
        </div>
      </div>

      {/* Documents */}
      <div className="flex-1 overflow-y-auto px-8 py-6">
        {isLoading ? (
          <div className="flex justify-center py-16"><Spinner size="md" /></div>
        ) : !docs || docs.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-48 text-center">
            <FileText size={40} className="text-[#ddd] mb-3" />
            <p className="text-[#999] font-medium">Документов нет</p>
            <p className="text-[#bbb] text-sm mt-1">Запустите загрузку отчётности</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {docs.map(doc => (
              <button
                key={doc.id}
                onClick={() => onDocClick(doc)}
                className="text-left p-5 rounded-[18px] bg-white/40 hover:bg-white/65 border border-white/50 hover:border-white/70 transition-all hover:shadow-sm group"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap mb-2">
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${DOC_TYPE_COLOR[doc.doc_type] ?? 'bg-[#999]/10 text-[#666]'}`}>
                        {DOC_TYPE_LABEL[doc.doc_type] ?? `Тип ${doc.doc_type}`}
                      </span>
                      {doc.year > 0 && (
                        <span className="text-xs text-[#888] font-mono">{doc.year}</span>
                      )}
                      {doc.text_content && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-[#34C759]/10 text-[#34C759]">
                          текст
                        </span>
                      )}
                    </div>
                    <p className="text-sm font-semibold text-[#1A1A1A] leading-snug line-clamp-2">
                      {doc.title}
                    </p>
                    {doc.text_content && (
                      <p className="text-xs text-[#888] mt-2 line-clamp-3 leading-relaxed">
                        {doc.text_content.slice(0, 220)}
                      </p>
                    )}
                  </div>
                  <ChevronRight size={16} className="text-[#ccc] group-hover:text-[#007AFF] mt-1 flex-shrink-0 transition-colors" />
                </div>
                {/* Bottom actions */}
                <div className="flex items-center gap-2 mt-3 pt-3 border-t border-white/30">
                  <span className="text-xs text-[#007AFF] font-medium group-hover:underline">
                    {doc.text_content ? 'Читать документ' : 'Нет текста'}
                  </span>
                  {doc.url && (
                    <a
                      href={doc.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={e => e.stopPropagation()}
                      className="ml-auto flex items-center gap-1 text-xs text-[#888] hover:text-[#007AFF] transition-colors"
                    >
                      <Download size={11} />
                      Архив
                    </a>
                  )}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// ── Page ──────────────────────────────────────────────────────
export const DisclosurePage: React.FC = () => {
  const qc = useQueryClient();
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin';
  const [search, setSearch] = useState('');
  const [selectedInn, setSelectedInn] = useState<string | null>(null);
  const [openDoc, setOpenDoc] = useState<DisclosureDocument | null>(null);
  const [showClearConfirm, setShowClearConfirm] = useState(false);
  const [clearing, setClearing] = useState(false);

  const { data: companies, isLoading } = useQuery({
    queryKey: ['disclosure-companies'],
    queryFn: () => disclosureApi.listCompanies(),
    staleTime: 60_000,
  });

  const filtered = (companies ?? []).filter(c =>
    !search.trim() ||
    c.name.toLowerCase().includes(search.toLowerCase()) ||
    c.inn.includes(search)
  );

  const selectedCompany = (companies ?? []).find(c => c.inn === selectedInn) ?? null;

  const handleClear = async () => {
    setClearing(true);
    try {
      await fetch('/api/v1/disclosure/all', {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${localStorage.getItem(TOKEN_KEY) || ''}` },
      });
      qc.invalidateQueries({ queryKey: ['disclosure-companies'] });
      setSelectedInn(null);
    } finally {
      setClearing(false);
      setShowClearConfirm(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-0px)] overflow-hidden">
      {/* ── Left sidebar ── */}
      <div className="w-[300px] flex-shrink-0 border-r border-white/30 bg-white/20 backdrop-blur-sm flex flex-col overflow-hidden">
        <LeftPanel
          companies={filtered}
          loading={isLoading}
          search={search}
          onSearch={setSearch}
          selectedInn={selectedInn}
          onSelect={setSelectedInn}
          onClearAll={isAdmin ? () => setShowClearConfirm(true) : undefined}
        />
      </div>

      {/* ── Center ── */}
      <div className="flex-1 overflow-hidden bg-white/10">
        {selectedCompany ? (
          <CompanyDetail company={selectedCompany} onDocClick={setOpenDoc} />
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="p-6 rounded-[24px] bg-white/30">
              <Building2 size={48} className="text-[#ddd] mx-auto mb-3" />
              <p className="text-[#999] font-medium">Выберите компанию</p>
              <p className="text-[#bbb] text-sm mt-1">из списка слева</p>
            </div>
          </div>
        )}
      </div>

      {/* ── Document text overlay ── */}
      {openDoc && (
        <DocTextOverlay
          doc={openDoc}
          onClose={() => setOpenDoc(null)}
          onTextUpdated={(docId, newText) => {
            // Update the cached document text
            setOpenDoc(prev => prev?.id === docId ? { ...prev, text_content: newText } : prev);
            if (selectedInn) qc.invalidateQueries({ queryKey: ['disclosure-docs', selectedInn] });
          }}
        />
      )}

      {/* ── Clear confirm ── */}
      {showClearConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm">
          <div className="bg-white/90 backdrop-blur-xl rounded-[20px] p-6 w-80 shadow-2xl">
            <p className="font-semibold text-[#1A1A1A]">Удалить все данные?</p>
            <p className="text-sm text-[#888] mt-1">Все компании, документы и тексты будут удалены.</p>
            <div className="flex gap-2 mt-5">
              <button onClick={handleClear} disabled={clearing}
                className="flex-1 py-2 rounded-[10px] bg-[#FF3B30] text-white text-sm font-medium disabled:opacity-50">
                {clearing ? 'Удаляю...' : 'Удалить'}
              </button>
              <button onClick={() => setShowClearConfirm(false)}
                className="flex-1 py-2 rounded-[10px] bg-black/5 text-[#555] text-sm">
                Отмена
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
