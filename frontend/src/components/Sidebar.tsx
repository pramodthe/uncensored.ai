import { Globe, Sparkles, Brain, ChevronLeft, ChevronRight, Plus, Settings } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useState } from 'react';

function WebSearchIcon({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 512 406.8"
      className={className}
      fill="currentColor"
      aria-hidden="true"
    >
      <path d="M29.27 0l373.81 0c16.11,0 29.27,13.16 29.27,29.27l0 90.8c-2.23,-1.1 -4.49,-2.14 -6.77,-3.13l-2.03 -0.92c-3.56,-1.47 -7.17,-2.82 -10.83,-4.02l0 -30.06 0.14 0 -392.03 0 0 221.61c0,4.5 3.6,8.09 8.09,8.09l193.04 0c0.54,1.42 1.1,2.83 1.69,4.24 1.97,4.78 4.23,9.48 6.73,14.09l-201.11 0c-16.11,0 -29.27,-13.19 -29.27,-29.27l0 -271.43c0,-16.11 13.16,-29.27 29.27,-29.27zm335.71 140.37c31.07,0 60.75,12.29 82.72,34.27 30.33,30.33 41.62,75.06 29.4,116.14 -2.84,9.53 -6.86,18.55 -11.88,26.89l45.3 49.38c2.09,2.27 1.95,5.82 -0.33,7.91l-33.26 30.38c-2.27,2.08 -5.81,1.92 -7.89,-0.35l-43.34 -47.67c-18.35,11.18 -39.23,17.01 -60.72,17.01 -31.07,0 -60.75,-12.3 -82.71,-34.27 -10.76,-10.75 -19.45,-23.64 -25.39,-37.98 -18.13,-43.67 -7.82,-94.22 25.4,-127.44 10.74,-10.76 23.63,-19.45 37.96,-25.39 13.8,-5.73 28.92,-8.88 44.74,-8.88zm66 50.98c-26.64,-26.64 -67.02,-34.65 -101.71,-20.29 -62.25,25.78 -76.57,106.06 -30.31,152.28 26.69,26.62 66.99,34.67 101.72,20.29 34.93,-14.5 57.63,-48.47 57.63,-86.29 0,-12.66 -2.5,-24.74 -7.04,-35.69 -4.74,-11.4 -11.68,-21.69 -20.29,-30.3zm-380.5 -80.99l272.03 0c-5.46,1.59 -10.83,3.48 -16.07,5.65l0.03 0.06c-9.35,3.87 -18.21,8.63 -26.46,14.15 -8.34,5.57 -16.07,11.93 -23.11,18.95l-0.12 0.12c-11.99,12.02 -21.69,25.72 -28.97,40.43l-177.33 0c-3.65,0 -6.65,-2.99 -6.65,-6.65l0 -66.06c0,-3.66 2.99,-6.65 6.65,-6.65zm-6.65 106.26l173.71 0c-1,3.61 -1.87,7.26 -2.6,10.93 -0.31,1.53 -0.59,3.07 -0.85,4.61l-170.26 0 0 -15.54zm0 42.37l168.17 0c0.05,5.17 0.37,10.36 0.95,15.54l-169.12 0 0 -15.54zm331.38 -226.09c7.99,0 14.46,6.47 14.46,14.46 0,7.98 -6.47,14.46 -14.46,14.46 -7.98,0 -14.46,-6.48 -14.46,-14.46 0.04,-7.99 6.51,-14.46 14.46,-14.46zm-97.95 0c7.98,0 14.46,6.47 14.46,14.46 0,7.98 -6.48,14.46 -14.46,14.46 -7.99,0 -14.46,-6.48 -14.46,-14.46 0,-7.99 6.47,-14.46 14.46,-14.46zm48.98 0c7.98,0 14.45,6.47 14.45,14.46 0,7.98 -6.47,14.46 -14.45,14.46 -7.99,0 -14.47,-6.48 -14.47,-14.46 0,-7.99 6.48,-14.46 14.47,-14.46z" />
    </svg>
  );
}

export type ChatMode = 'search' | 'deep-research' | 'deep-insight';

interface SidebarProps {
  activeMode: ChatMode;
  onModeChange: (mode: ChatMode) => void;
}

export function Sidebar({ activeMode, onModeChange }: SidebarProps) {
  const [isCollapsed, setIsCollapsed] = useState(false);

  const modes = [
    {
      id: 'search',
      label: 'AI Search',
      icon: WebSearchIcon,
      description: 'Quick answers',
    },
    {
      id: 'deep-research',
      label: 'Deep Research',
      icon: Globe,
      description: 'Thorough investigation',
    },
    {
      id: 'deep-insight',
      label: 'Deep Insight',
      icon: Brain,
      description: 'Knowledge Graph & RAG',
    },
  ];

  return (
    <aside className={cn(
      "flex flex-col border-r border-vencensored-border bg-vencensored-sidebar transition-all duration-300 ease-in-out relative z-30",
      isCollapsed ? "w-16" : "w-64"
    )}>
      <div className="h-16 flex items-center justify-between px-4 border-b border-vencensored-border/50">
        {!isCollapsed && (
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-md bg-vencensored-accent/10 flex items-center justify-center border border-vencensored-accent/20">
              <Sparkles className="w-4 h-4 text-vencensored-accent" />
            </div>
            <span className="font-serif font-bold tracking-tight text-lg text-vencensored-text">vencensored</span>
          </div>
        )}
        {isCollapsed && (
          <div className="w-full flex justify-center">
             <Sparkles className="w-5 h-5 text-vencensored-accent" />
          </div>
        )}
        <button 
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="p-1.5 hover:bg-vencensored-hover rounded-md text-vencensored-muted transition-colors"
        >
          {isCollapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      <div className="flex-1 overflow-y-auto py-4 px-6 space-y-6">
        <div>
          {!isCollapsed && <p className="px-3 text-[10px] font-bold uppercase tracking-[0.15em] text-vencensored-muted mb-2">Modes</p>}
          <nav className="space-y-1">
            {modes.map((mode) => {
              const Icon = mode.icon;
              const isActive = activeMode === mode.id;

              return (
                <button
                  key={mode.id}
                  onClick={() => onModeChange(mode.id as ChatMode)}
                  className={cn(
                    'w-full flex items-center gap-3 p-2.5 rounded transition-all duration-200 group relative',
                    isActive
                      ? 'bg-vencensored-hover text-vencensored-text border border-vencensored-border/30 shadow-sm'
                      : 'text-vencensored-muted hover:bg-vencensored-hover/50 hover:text-vencensored-text border border-transparent'
                  )}
                >
                  <Icon className={cn(
                    'w-5 h-5 shrink-0 transition-transform duration-200',
                    mode.id === 'search' ? 'group-hover:scale-105' : '',
                    isActive ? 'text-vencensored-text' : 'text-vencensored-muted'
                  )} />
                  {!isCollapsed && (
                    <div className="text-left">
                      <p className="text-sm font-medium">{mode.label}</p>
                    </div>
                  )}
                  {isActive && !isCollapsed && (
                     <div className="absolute right-3 w-1.5 h-1.5 rounded-full bg-vencensored-accent" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div>
          {!isCollapsed && <p className="px-3 text-[10px] font-bold uppercase tracking-[0.15em] text-vencensored-muted mb-2">History</p>}
          <div className="space-y-1">
            <button className="w-full flex items-center gap-3 p-2.5 rounded text-vencensored-muted hover:bg-vencensored-hover/50 hover:text-vencensored-text transition-all group">
               <Plus className="w-5 h-5 shrink-0" />
               {!isCollapsed && <span className="text-sm font-medium">New Chat</span>}
            </button>
          </div>
        </div>
      </div>

      <div className="p-3 border-t border-vencensored-border/50">
        <button className="w-full flex items-center gap-3 p-2.5 rounded text-vencensored-muted hover:bg-vencensored-hover/50 hover:text-vencensored-text transition-all group">
          <Settings className="w-5 h-5 shrink-0" />
          {!isCollapsed && <span className="text-sm font-medium">Settings</span>}
        </button>
      </div>
    </aside>
  );
}
