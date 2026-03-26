import { useEffect, useRef, type RefObject } from 'react';
import {
  ChevronDown,
  Loader2,
  MessageSquarePlus,
  Plus,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';

import { Message, MessageContent } from '@/components/ai-elements/message';
import {
  PromptInput,
  type PromptInputMessage,
  PromptInputSubmit,
  PromptInputTextarea,
} from '@/components/ai-elements/prompt-input';
import { ActionBar } from '@/components/ActionBar';
import { cn } from '@/lib/utils';
import { CitationHighlight } from '@/features/citations/components/CitationHighlight';
import { InlineSourcesSection } from '@/features/chat/components/InlineSourcesSection';
import { MessagePartRenderer } from '@/features/chat/components/MessagePartRenderer';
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
  onNewChat: () => void;
  isLoading: boolean;
  lastAssistantMessageId: string | undefined;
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
  onNewChat,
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
    <section className="editorial-frame flex h-full min-h-0 flex-col">
      <div className="flex items-start justify-between gap-4 border-b border-border/55 px-4 py-4 sm:px-6 lg:px-8">
        <div className="pt-1 text-sm text-muted-foreground">
          <p className="font-serif text-[1.05rem] text-foreground">Private research conversation</p>
          <p className="mt-1 hidden text-[0.96rem] sm:block">
            Ask, inspect, refine, and follow threads without the visual noise of a dashboard.
          </p>
        </div>

        <button
          type="button"
          onClick={onNewChat}
          className="inline-flex h-12 items-center gap-2 rounded-2xl border border-border/65 bg-paper-elevated px-4 text-[1.05rem] text-foreground transition-colors hover:bg-card"
        >
          <MessageSquarePlus className="h-4.5 w-4.5" strokeWidth={1.6} />
          <span>New chat</span>
          <ChevronDown className="h-4 w-4 text-muted-foreground" strokeWidth={1.6} />
        </button>
      </div>

      <div className="relative min-h-0 flex-1 overflow-hidden">
        <div
          className={cn(
            'h-full overflow-y-auto',
            messages.length === 0 ? 'px-4 pb-[13.5rem] sm:px-6 lg:px-8' : 'px-4 pb-[13.5rem] sm:px-6 lg:px-8'
          )}
        >
          {messages.length === 0 && !isLoading ? (
            <div className="mx-auto flex min-h-full w-full max-w-[1140px] flex-col items-center justify-center pb-20 pt-20 text-center">
              <div className="max-w-xl space-y-5">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border border-border/65 bg-paper-elevated text-foreground">
                  <Sparkles className="h-4.5 w-4.5" strokeWidth={1.5} />
                </div>
                <h1 className="text-[2.4rem] leading-none text-foreground sm:text-[3rem]">Venice</h1>
                <p className="text-[1.35rem] leading-[1.55] text-foreground sm:text-[1.5rem]">
                  Hello. How can I help you think through this today?
                </p>
                <p className="mx-auto max-w-lg text-[1.02rem] leading-8 text-muted-foreground">
                  A quieter research space for drafting questions, exploring sources, and following an idea without
                  distraction.
                </p>
              </div>
            </div>
          ) : (
            <div className="mx-auto w-full max-w-[920px] space-y-12 py-10 sm:py-12">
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
                <div className="flex items-center gap-3 rounded-2xl border border-border/65 bg-paper-elevated px-4 py-3 text-[0.98rem] text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>{status === 'submitted' ? 'Submitting question...' : 'Writing the reply...'}</span>
                </div>
              )}

              {error && (
                <p className="rounded-2xl border border-border/65 bg-paper-elevated px-4 py-3 text-[0.98rem] text-foreground">
                  Something went wrong. Please try again.
                </p>
              )}

              <div ref={messagesEndRef} className="h-24" />
            </div>
          )}
        </div>

        <div className="pointer-events-none absolute inset-x-0 bottom-0 z-20">
          <div className="bg-gradient-to-t from-background via-background/92 to-transparent px-4 pb-5 pt-16 sm:px-6 lg:px-8">
            <div className="mx-auto w-full max-w-[980px]">
              <div className="pointer-events-auto mb-5 flex justify-center">
                <button
                  type="button"
                  className="inline-flex items-center gap-2 text-[1rem] text-foreground/90 transition-opacity hover:opacity-70"
                >
                  <Sparkles className="h-4 w-4 text-primary" strokeWidth={1.5} />
                  <span>Upgrade to Pro</span>
                </button>
              </div>

              <EditorialComposer
                inputRef={inputRef}
                inputValue={inputValue}
                status={status}
                isLoading={isLoading}
                onInputChange={onInputChange}
                onSubmit={onSubmit}
                onStop={onStop}
                placeholder={messages.length === 0 ? 'Ask anything privately...' : 'Ask a follow-up privately...'}
              />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function EditorialComposer({
  inputRef,
  inputValue,
  status,
  isLoading,
  onInputChange,
  onSubmit,
  onStop,
  placeholder,
}: {
  inputRef: RefObject<HTMLTextAreaElement | null>;
  inputValue: string;
  status: 'submitted' | 'streaming' | 'ready' | 'error';
  isLoading: boolean;
  onInputChange: (value: string) => void;
  onSubmit: () => void;
  onStop: () => void;
  placeholder: string;
}) {
  return (
    <PromptInput
      className={cn(
        'editorial-paper w-full',
        '[&_[data-slot=input-group]]:rounded-[1.9rem]',
        '[&_[data-slot=input-group]]:border-0',
        '[&_[data-slot=input-group]]:bg-transparent',
        '[&_[data-slot=input-group]]:p-0',
        '[&_[data-slot=input-group]]:shadow-none'
      )}
      onSubmit={(message: PromptInputMessage, event) => {
        event.preventDefault();
        onInputChange(message.text);
        requestAnimationFrame(() => onSubmit());
      }}
    >
      <div className="min-h-[132px] px-5 pb-4 pt-5 sm:px-6">
        <PromptInputTextarea
          ref={inputRef}
          value={inputValue}
          onChange={(event) => onInputChange(event.target.value)}
          placeholder={placeholder}
          className="min-h-[64px] border-0 bg-transparent px-0 py-0 text-[1.08rem] leading-8 text-foreground shadow-none outline-none placeholder:text-muted-foreground focus-visible:ring-0 resize-none"
        />

        <div className="mt-4 flex items-center justify-between gap-4 border-t border-border/55 pt-4">
          <div className="flex items-center gap-2">
            <button
              type="button"
              className="flex h-10 w-10 items-center justify-center rounded-2xl bg-accent/55 text-foreground transition-colors hover:bg-accent"
            >
              <Plus className="h-4 w-4" strokeWidth={1.7} />
            </button>
            <button
              type="button"
              className="flex h-10 w-10 items-center justify-center rounded-2xl bg-accent/55 text-foreground transition-colors hover:bg-accent"
            >
              <SlidersHorizontal className="h-4 w-4" strokeWidth={1.7} />
            </button>
            <button
              type="button"
              className="inline-flex h-10 items-center gap-2 rounded-2xl bg-accent/55 px-4 text-[1rem] text-foreground transition-colors hover:bg-accent"
            >
              <Sparkles className="h-4 w-4" strokeWidth={1.5} />
              <span>Auto</span>
              <ChevronDown className="h-4 w-4 text-muted-foreground" strokeWidth={1.6} />
            </button>
          </div>

          <PromptInputSubmit
            status={status}
            onStop={onStop}
            disabled={!inputValue.trim() && !isLoading}
            className={cn(
              'flex h-10 w-10 items-center justify-center rounded-2xl bg-primary/90 text-foreground shadow-none transition-all hover:bg-primary',
              !inputValue.trim() && !isLoading ? 'opacity-55' : 'opacity-100'
            )}
          />
        </div>
      </div>
    </PromptInput>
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
        <MessageContent className="group-[.is-user]:rounded-[1.7rem] group-[.is-user]:border group-[.is-user]:border-border/65 group-[.is-user]:bg-secondary/90 group-[.is-user]:px-5 group-[.is-user]:py-4 group-[.is-user]:text-[1.04rem] group-[.is-user]:leading-8 group-[.is-user]:shadow-none">
          <p>{text}</p>
        </MessageContent>
      </Message>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3 px-1">
        <div className="flex h-8 w-8 items-center justify-center rounded-2xl border border-border/65 bg-paper-elevated text-foreground">
          <Sparkles className="h-3.5 w-3.5" strokeWidth={1.55} />
        </div>
        <div>
          <p className="font-serif text-[1.55rem] leading-none text-foreground">Venice</p>
          <p className="mt-1 text-[0.82rem] uppercase tracking-[0.16em] text-muted-foreground">
            {isLatestAssistant ? 'Present thought' : 'Archived response'}
          </p>
        </div>
      </div>

      <Message
        from="assistant"
        className={cn(
          'rounded-[1.9rem] border border-transparent px-4 py-1 transition-colors sm:px-5',
          isSelected && 'border-border/60 bg-accent/10'
        )}
        onClick={() => onSelectMessage(message.id)}
      >
        <MessageContent className="w-full max-w-none bg-transparent px-0 text-[1.06rem] leading-[1.75] text-foreground shadow-none">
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

          <div className="mt-8 border-t border-border/55 pt-5">
            <InlineSourcesSection
              sources={sources}
              selectedSourceId={selectedSourceId}
              onSelectSource={onSelectSource}
            />
          </div>

          <div className="mt-6 flex items-center justify-between opacity-0 transition-opacity duration-300 group-hover:opacity-100">
            <p className="text-[0.82rem] uppercase tracking-[0.16em] text-muted-foreground">
              {isLatestAssistant ? 'Freshly generated' : 'Earlier thread'}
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
