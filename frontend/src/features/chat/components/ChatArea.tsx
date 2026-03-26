import { useEffect, useRef } from 'react';
import { Loader2, Sparkles, Plus } from 'lucide-react';
import { Message, MessageContent } from '@/components/ai-elements/message';
import {
  PromptInput,
  type PromptInputMessage,
  PromptInputSubmit,
  PromptInputTextarea,
} from '@/components/ai-elements/prompt-input';
import { cn } from '@/lib/utils';
import { ActionBar } from '@/components/ActionBar';
import { CitationHighlight } from '@/features/citations/components/CitationHighlight';
import { MessagePartRenderer } from '@/features/chat/components/MessagePartRenderer';
import { InlineSourcesSection } from '@/features/chat/components/InlineSourcesSection';
import { getMessageSources, getMessageText } from '@/features/chat/lib/chatParts';
import type { ChatUIMessage } from '@/features/chat/types';

interface ChatAreaProps {
  messages: ChatUIMessage[];
  inputValue: string;
  status: 'submitted' | 'streaming' | 'ready' | 'error';
  error?: Error;
  selectedMessageId?: string;
  selectedSourceId?: string;
  onInputChange: (value: string) => void;
  onSubmit: () => void;
  onStop: () => void;
  onSelectMessage: (messageId: string) => void;
  onFollowup: (question: string) => void;
  onSelectSource: (sourceId: string) => void;
  isLoading: boolean; // Added as prop
  lastAssistantMessageId: string | undefined; // Added as prop
}

export function ChatArea({
  messages,
  status,
  onInputChange,
  inputValue,
  onSubmit,
  onStop,
  onFollowup,
  isLoading,
  error,
  selectedMessageId,
  selectedSourceId,
  onSelectMessage,
  onSelectSource,
  lastAssistantMessageId,
}: ChatAreaProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        inputRef.current?.focus();
      }
    };

    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  return (
    <section className={cn(
      "relative flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden transition-colors duration-500",
      messages.length === 0 ? "bg-vencensored-main overflow-hidden" : "bg-vencensored-main"
    )}>
      <div className={cn(
        "min-h-0 flex-1 overflow-y-auto",
        messages.length === 0 ? "flex items-center justify-center pb-[10vh]" : ""
      )}>
        <div className={cn(
          "mx-auto px-4 sm:px-6",
          messages.length === 0 ? "w-full max-w-4xl" : "max-w-3xl py-8 sm:py-12 pb-44 sm:pb-48 space-y-12"
        )}>
          {messages.length === 0 && !isLoading && (
            <div className="flex flex-col items-center gap-8 animate-in fade-in slide-in-from-bottom-8 duration-1000">
              <PromptInput
                className="w-full max-w-2xl px-4 [&_[data-slot=input-group]]:rounded-2xl [&_[data-slot=input-group]]:bg-white [&_[data-slot=input-group]]:border-vencensored-border [&_[data-slot=input-group]]:shadow-[0_4px_12px_rgba(0,0,0,0.05)] [&_[data-slot=input-group]]:p-2.5 [&_[data-slot=input-group]]:transition-all [&_[data-slot=input-group]]:focus-within:ring-2 [&_[data-slot=input-group]]:focus-within:ring-vencensored-accent/20 [&_[data-slot=input-group]]:min-h-[64px]"
                onSubmit={(message: PromptInputMessage, event) => {
                  event.preventDefault();
                  onInputChange(message.text);
                  requestAnimationFrame(() => onSubmit());
                }}
              >
                <PromptInputTextarea
                  ref={inputRef}
                  value={inputValue}
                  onChange={(event) => onInputChange(event.target.value)}
                  placeholder="Ask anything privately..."
                  className="min-h-[56px] border-0 bg-transparent px-4 py-2 text-vencensored-text placeholder:text-vencensored-muted shadow-none focus-visible:ring-0 text-lg resize-none outline-none"
                />
                <div data-align="block-end" className="flex justify-end w-full pr-2 pb-2">
                  <PromptInputSubmit
                    status={status}
                    onStop={onStop}
                    disabled={!inputValue.trim() && !isLoading}
                    className={cn(
                      'rounded-xl bg-vencensored-accent text-white hover:bg-vencensored-accent/90 transition-colors px-5 py-2 h-10 w-10 flex items-center justify-center',
                      !inputValue.trim() && !isLoading ? 'opacity-0 scale-90' : 'opacity-100 scale-100'
                    )}
                  />
                </div>
              </PromptInput>

              <div className="flex flex-wrap justify-center gap-3">
                 {[
                   { label: 'Summarize', icon: <Sparkles className="w-3.5 h-3.5" /> },
                   { label: 'Critique', icon: <Plus className="w-3.5 h-3.5 rotate-45" /> },
                   { label: 'Imagine', icon: <Sparkles className="w-3.5 h-3.5 text-vencensored-accent" /> },
                   { label: 'More', icon: <Plus className="w-3.5 h-3.5" /> }
                 ].map(item => (
                   <button 
                    key={item.label}
                    onClick={() => onFollowup(item.label)}
                    className="px-5 py-2.5 rounded-full bg-white border border-vencensored-border text-vencensored-text text-sm font-medium hover:bg-vencensored-hover transition-all shadow-sm hover:scale-105 flex items-center gap-2"
                   >
                     {item.icon}
                     {item.label}
                   </button>
                 ))}
              </div>
            </div>
          )}

          {messages.map((message) => (
            <MessageRow
              key={message.id}
              message={message}
              isSelected={selectedMessageId === message.id}
              isLatestAssistant={lastAssistantMessageId === message.id}
              selectedSourceId={selectedSourceId}
              onSelectMessage={onSelectMessage}
              onFollowup={onFollowup}
              onSelectSource={onSelectSource}
              isStreaming={isLoading && lastAssistantMessageId === message.id}
            />
          ))}

          {isLoading && (
            <div className="flex items-center gap-3 text-[15px] text-vencensored-muted transition-opacity animate-pulse">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>{status === 'submitted' ? 'Submitting question...' : 'Generating answer...'}</span>
            </div>
          )}

          {error && (
            <p className="text-[15px] text-vencensored-accent font-medium">
              Something went wrong. Please try again.
            </p>
          )}

          <div ref={messagesEndRef} className="h-32" />
        </div>
      </div>

      {messages.length > 0 && (
        <div className="absolute inset-x-0 bottom-0 z-20 pointer-events-none">
          <div className="px-4 sm:px-6 pb-6 sm:pb-8 pt-12 bg-gradient-to-t from-vencensored-main via-vencensored-main/80 to-transparent">
            <PromptInput
              className="mx-auto w-full max-w-3xl pointer-events-auto [&_[data-slot=input-group]]:rounded-2xl [&_[data-slot=input-group]]:bg-white [&_[data-slot=input-group]]:border-vencensored-border [&_[data-slot=input-group]]:shadow-[0_4px_12px_rgba(0,0,0,0.1)] [&_[data-slot=input-group]]:p-2 [&_[data-slot=input-group]]:transition-all [&_[data-slot=input-group]]:focus-within:ring-2 [&_[data-slot=input-group]]:focus-within:ring-vencensored-accent/20 [&_[data-slot=input-group]]:min-h-[60px]"
              onSubmit={(message: PromptInputMessage, event) => {
                event.preventDefault();
                onInputChange(message.text);
                requestAnimationFrame(() => onSubmit());
              }}
            >
              <div className="absolute -top-10 left-1/2 -translate-x-1/2 pointer-events-auto z-50">
                 <button className="text-[12px] font-bold text-vencensored-accent hover:opacity-80 transition-all duration-200 uppercase tracking-widest whitespace-nowrap">
                   Upgrade to Pro
                 </button>
              </div>
              <PromptInputTextarea
                ref={inputRef}
                value={inputValue}
                onChange={(event) => onInputChange(event.target.value)}
                placeholder="Ask follow-up..."
                className="min-h-[44px] border-0 bg-transparent px-3 py-2 text-vencensored-text shadow-none focus-visible:ring-0 text-[16px] resize-none outline-none placeholder:text-vencensored-muted"
              />
              <div data-align="block-end" className="flex items-center justify-between px-2 pb-1 w-full">
                <div className="flex items-center gap-3">
                   <button type="button" className="p-1.5 text-vencensored-muted hover:text-vencensored-text hover:bg-vencensored-hover rounded-md transition-all">
                     <Plus className="w-4 h-4" />
                   </button>
                   <button type="button" className="px-3 py-1 rounded-full bg-vencensored-hover text-vencensored-text text-[11px] font-bold flex items-center gap-1.5 hover:bg-vencensored-border transition-all">
                     <Sparkles className="w-3 h-3" />
                     AUTO
                   </button>
                </div>
                <PromptInputSubmit
                  status={status}
                  onStop={onStop}
                  disabled={!inputValue.trim() && !isLoading}
                  className={cn(
                    'rounded-xl bg-vencensored-accent text-white hover:bg-vencensored-accent/90 transition-all px-4 py-1.5 h-10 w-10 flex items-center justify-center shadow-lg',
                    !inputValue.trim() && !isLoading ? 'opacity-50 scale-90' : 'opacity-100 scale-100'
                  )}
                />
              </div>
            </PromptInput>
          </div>
        </div>
      )}
    </section>
  );
}

function MessageRow({
  message,
  isSelected,
  isLatestAssistant,
  selectedSourceId,
  onSelectMessage,
  onFollowup,
  onSelectSource,
  isStreaming,
}: {
  message: ChatUIMessage;
  isSelected: boolean;
  isLatestAssistant: boolean;
  selectedSourceId?: string;
  onSelectMessage: (messageId: string) => void;
  onFollowup: (question: string) => void;
  onSelectSource: (sourceId: string) => void;
  isStreaming: boolean;
}) {
  const text = getMessageText(message);
  const sources = getMessageSources(message);

  if (message.role === 'user') {
    return (
      <Message from="user">
        <MessageContent className="group-[.is-user]:rounded-[24px] group-[.is-user]:bg-vencensored-user-msg group-[.is-user]:px-6 group-[.is-user]:py-4 group-[.is-user]:shadow-none">
          <p className="text-[16px] leading-[1.6]"> {text}</p>
        </MessageContent>
      </Message>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2.5 px-2">
        <div className="w-6 h-6 rounded-md bg-vencensored-accent/10 flex items-center justify-center border border-vencensored-accent/20">
          <Sparkles className="w-3.5 h-3.5 text-vencensored-accent" />
        </div>
        <span className="text-[13px] font-bold text-vencensored-text tracking-wide uppercase">VENCENSORED</span>
      </div>
      
    <Message
      from="assistant"
      className={cn(
        'p-2 sm:p-0 bg-transparent transition-colors',
        isSelected ? 'bg-vencensored-hover/10' : ''
      )}
      onClick={() => onSelectMessage(message.id)}
    >
      <MessageContent className="w-full max-w-none bg-transparent shadow-none px-0 group-[.is-assistant]:text-vencensored-text font-sans text-[16px] leading-[1.6]">
          <div className="space-y-6">
            {message.parts.map((part, index) => (
              <MessagePartRenderer
                key={`${message.id}-${part.type}-${index}`}
                part={part}
                message={message}
                index={index}
                onFollowup={onFollowup}
                isStreaming={isStreaming}
              />
            ))}
          </div>

          {sources.length > 0 && (
            <div className="mt-8">
              <CitationHighlight
                sources={sources}
                selectedSourceId={selectedSourceId}
                onCitationClick={onSelectSource}
              />
            </div>
          )}

          <div className="mt-8 border-t border-vencensored-border/30 pt-4">
             <InlineSourcesSection
               sources={sources}
               selectedSourceId={selectedSourceId}
               onSelectSource={onSelectSource}
             />
          </div>

          <div className="mt-6 flex items-center justify-between opacity-0 group-hover:opacity-100 transition-opacity duration-300">
            <p className="text-[11px] font-medium text-vencensored-muted uppercase tracking-widest">
              {isLatestAssistant ? 'Freshly Generated' : 'Historical Insight'}
            </p>
            <ActionBar
              messageId={message.id}
              onCopy={() => navigator.clipboard.writeText(text)}
              onShare={() => navigator.share?.({ text })}
            />
          </div>
        </MessageContent>
      </Message>
    </div>
  );
}
