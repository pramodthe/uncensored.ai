import {
  BookOpen,
  Bot,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Code2,
  FolderPlus,
  Gift,
  Grip,
  LibraryBig,
  MessageSquareText,
  MoreHorizontal,
  PanelLeft,
  Search,
  Settings,
  Sparkles,
} from 'lucide-react';
import { useMemo, useState } from 'react';

import { cn } from '@/lib/utils';

export type ChatMode = 'search' | 'deep-research' | 'deep-insight';

interface SidebarProps {
  activeMode: ChatMode;
  onModeChange: (mode: ChatMode) => void;
  onNewChat: () => void;
}

const primaryNav = [
  { id: 'search', label: 'Chat', icon: MessageSquareText },
  { id: 'deep-research', label: 'Studio', icon: Sparkles },
  { id: 'deep-insight', label: 'Characters', icon: Bot },
] as const;

const secondaryNav = [
  { label: 'Feed', icon: LibraryBig },
  { label: 'API', icon: Code2 },
  { label: 'Token Dashboard', icon: Grip },
  { label: 'Settings', icon: Settings },
];

const recentChats = [
  'Give me news about Iran and USA',
  'What is OpenAI?',
  'Hi',
];

export function Sidebar({ activeMode, onModeChange, onNewChat }: SidebarProps) {
  const [isCollapsed, setIsCollapsed] = useState(false);

  const activeLabel = useMemo(
    () => primaryNav.find((item) => item.id === activeMode)?.label ?? 'Chat',
    [activeMode]
  );

  return (
    <aside
      className={cn(
        'hidden h-full shrink-0 border-r border-border/70 bg-sidebar text-sidebar-foreground transition-all duration-300 ease-in-out md:flex md:flex-col',
        isCollapsed ? 'w-[88px]' : 'w-[304px]'
      )}
    >
      <div className="flex items-center justify-between px-6 pb-5 pt-6">
        {isCollapsed ? (
          <div className="flex w-full items-center justify-center">
            <PanelLeft className="h-5 w-5 text-muted-foreground" />
          </div>
        ) : (
          <>
            <button
              type="button"
              onClick={onNewChat}
              className="font-serif text-[2.6rem] font-semibold leading-none tracking-[-0.05em] text-foreground transition-opacity hover:opacity-75"
            >
              Venice
            </button>
            <button
              type="button"
              className="rounded-full border border-border/60 bg-paper-elevated px-2 py-2 text-muted-foreground transition-colors hover:text-foreground"
              aria-label="Archive tools"
            >
              <PanelLeft className="h-4 w-4" />
            </button>
          </>
        )}
      </div>

      <div className="flex items-center justify-between px-4 pb-4">
        {!isCollapsed && (
          <button
            type="button"
            className="flex min-h-11 flex-1 items-center gap-3 rounded-2xl px-4 text-[1rem] text-muted-foreground transition-colors hover:bg-accent/40 hover:text-foreground"
          >
            <Search className="h-4.5 w-4.5" />
            <span>Search</span>
          </button>
        )}
        <button
          type="button"
          onClick={() => setIsCollapsed((value) => !value)}
          className={cn(
            'flex h-10 w-10 items-center justify-center rounded-full border border-border/60 bg-paper-elevated text-muted-foreground transition-colors hover:text-foreground',
            isCollapsed && 'mx-auto'
          )}
          aria-label={isCollapsed ? 'Expand archive' : 'Collapse archive'}
        >
          {isCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto px-3 pb-4">
        <nav className="space-y-1">
          {primaryNav.map((item) => {
            const Icon = item.icon;
            const isActive = activeMode === item.id;

            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onModeChange(item.id)}
                className={cn(
                  'flex w-full items-center gap-3 rounded-2xl border px-4 py-3 text-left transition-all duration-300 ease-in-out',
                  isActive
                    ? 'border-border bg-sidebar-accent text-foreground shadow-[0_1px_0_rgba(90,77,55,0.04)]'
                    : 'border-transparent text-muted-foreground hover:bg-accent/30 hover:text-foreground',
                  isCollapsed && 'justify-center px-0'
                )}
              >
                <Icon className="h-4.5 w-4.5 shrink-0" strokeWidth={1.6} />
                {!isCollapsed && <span className="text-[1.05rem]">{item.label}</span>}
              </button>
            );
          })}
        </nav>

        {!isCollapsed && (
          <>
            <div className="mt-6 space-y-4 px-2">
              <button
                type="button"
                className="flex w-full items-center gap-3 text-left text-muted-foreground transition-colors hover:text-foreground"
              >
                <ChevronDown className="h-4 w-4" />
                <span className="text-[1.05rem]">Characters</span>
              </button>
              <p className="max-w-[19rem] text-[0.95rem] leading-8 text-muted-foreground">
                You haven&apos;t started any character chats yet. Browse public characters or create your own to get
                started.
              </p>
            </div>

            <nav className="mt-6 space-y-1">
              {secondaryNav.map((item) => {
                const Icon = item.icon;

                return (
                  <button
                    key={item.label}
                    type="button"
                    className="flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-left text-muted-foreground transition-colors hover:bg-accent/25 hover:text-foreground"
                  >
                    <Icon className="h-4.5 w-4.5 shrink-0" strokeWidth={1.55} />
                    <span className="text-[1.02rem]">{item.label}</span>
                  </button>
                );
              })}
            </nav>

            <div className="mt-6 border-t border-border/60 pt-5">
              <div className="flex items-center justify-between px-2 text-[0.78rem] font-semibold uppercase tracking-[0.16em] text-muted-foreground/75">
                <span>Folders</span>
                <FolderPlus className="h-4 w-4" />
              </div>
            </div>

            <div className="mt-5 border-t border-border/60 pt-5">
              <div className="flex items-center justify-between px-2 text-[0.78rem] font-semibold uppercase tracking-[0.16em] text-muted-foreground/75">
                <span>Chats</span>
                <MoreHorizontal className="h-4 w-4" />
              </div>
              <div className="mt-4 space-y-2">
                {recentChats.map((chat, index) => (
                  <button
                    key={chat}
                    type="button"
                    onClick={index === recentChats.length - 1 ? onNewChat : undefined}
                    className={cn(
                      'flex w-full items-center justify-between rounded-2xl px-4 py-3 text-left transition-colors',
                      index === recentChats.length - 1
                        ? 'bg-sidebar-accent text-foreground'
                        : 'text-muted-foreground hover:bg-accent/25 hover:text-foreground'
                    )}
                  >
                    <span className="truncate text-[1rem]">{chat}</span>
                    {index === recentChats.length - 1 && (
                      <span className="flex items-center gap-3 pl-3 text-muted-foreground">
                        <BookOpen className="h-4 w-4" />
                        <Settings className="h-4 w-4" />
                      </span>
                    )}
                  </button>
                ))}
              </div>
            </div>
          </>
        )}
      </div>

      {!isCollapsed && (
        <div className="border-t border-border/60 px-3 pb-4 pt-4">
          <button
            type="button"
            className="flex w-full items-center gap-3 rounded-2xl border border-border/60 bg-paper-elevated px-4 py-4 text-left text-foreground transition-colors hover:bg-card"
          >
            <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-accent/55 text-muted-foreground">
              <Gift className="h-4.5 w-4.5" />
            </span>
            <span className="text-[1rem] font-medium">Invite &amp; Earn $10</span>
          </button>

          <div className="mt-4 flex items-center gap-3 rounded-[1.75rem] px-2 py-3">
            <div className="grid h-14 w-14 place-items-center rounded-2xl bg-[linear-gradient(135deg,#43b2b1,#d55e45)] text-sm font-semibold text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,0.24)]">
              PT
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-[1.35rem] font-semibold tracking-[-0.02em] text-foreground">pramod thebe</p>
              <p className="text-[1rem] text-muted-foreground">9,708 Credits</p>
            </div>
            <button type="button" className="rounded-full p-2 text-muted-foreground transition-colors hover:text-foreground">
              <MoreHorizontal className="h-4 w-4" />
            </button>
          </div>

          <p className="px-2 pt-1 text-[0.78rem] uppercase tracking-[0.18em] text-muted-foreground/70">
            Active space: {activeLabel}
          </p>
        </div>
      )}
    </aside>
  );
}
