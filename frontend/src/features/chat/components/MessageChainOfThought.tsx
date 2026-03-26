import { useMemo, useState } from 'react';
import { BrainCircuit, CheckCircle2, ChevronDown, Loader2, Search, TextSearch } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import { cn } from '@/lib/utils';
import { getMessageSearchToolParts, getMessageText } from '@/features/chat/lib/chatParts';
import type { ChatUIMessage } from '@/features/chat/types';
import type { SourceRef } from '@/features/citations/types';

interface MessageChainOfThoughtProps {
  message: ChatUIMessage;
  sources: SourceRef[];
  isStreaming: boolean;
}

interface ReasoningStep {
  id: string;
  title: string;
  detail: string;
  status: 'complete' | 'active';
  icon: React.ComponentType<{ className?: string }>;
}

export function MessageChainOfThought({
  message,
  sources,
  isStreaming,
}: MessageChainOfThoughtProps) {
  const [isOpen, setIsOpen] = useState(false);
  const toolParts = getMessageSearchToolParts(message);
  const text = getMessageText(message);
  const hasStepSignal = message.parts.some((part) => part.type === 'step-start');

  const steps = useMemo<ReasoningStep[]>(() => {
    const derivedSteps: ReasoningStep[] = [];

    if (toolParts.length > 0 || hasStepSignal) {
      const latestToolPart = toolParts[toolParts.length - 1];
      const query = latestToolPart?.input?.query || 'Search query';
      const resultsCount = latestToolPart?.state === 'output-available' ? latestToolPart.output.count : 0;

      derivedSteps.push({
        id: 'search',
        title: 'Search the web',
        detail:
          latestToolPart?.state === 'output-available'
            ? `${resultsCount} sources collected for "${query}"`
            : `Looking for sources for "${query}"`,
        status: latestToolPart?.state === 'output-available' ? 'complete' : 'active',
        icon: Search,
      });
    }

    if (sources.length > 0) {
      derivedSteps.push({
        id: 'sources',
        title: 'Review linked sources',
        detail: `${sources.length} source attachments prepared for inspection`,
        status: 'complete',
        icon: TextSearch,
      });
    }

    if (text.trim() || isStreaming) {
      derivedSteps.push({
        id: 'synthesis',
        title: 'Compose the answer',
        detail: text.trim()
          ? 'The assistant synthesized the retrieved material into the final response'
          : 'The assistant is synthesizing the final response',
        status: text.trim() ? 'complete' : 'active',
        icon: BrainCircuit,
      });
    }

    return derivedSteps;
  }, [hasStepSignal, isStreaming, sources.length, text, toolParts]);

  if (steps.length === 0) {
    return null;
  }

  const activeSteps = steps.filter((step) => step.status === 'active').length;

  return (
    <Collapsible open={isOpen} onOpenChange={setIsOpen} className="rounded-2xl border border-border bg-card/80">
      <CollapsibleTrigger className="flex w-full items-center justify-between gap-4 px-4 py-3 text-left">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <BrainCircuit className="h-4 w-4 text-primary" />
            <span className="text-sm font-medium text-foreground">Reasoning trace</span>
            <Badge variant="outline" className="text-[11px] text-muted-foreground">
              {steps.length} steps
            </Badge>
            {activeSteps > 0 && (
              <Badge className="bg-amber-500 text-white hover:bg-amber-500">Live</Badge>
            )}
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            High-level workflow for how this answer was assembled.
          </p>
        </div>
        <ChevronDown className={cn('h-4 w-4 shrink-0 text-muted-foreground transition-transform', isOpen && 'rotate-180')} />
      </CollapsibleTrigger>

      <CollapsibleContent className="border-t border-border px-4 py-3">
        <div className="space-y-3">
          {steps.map((step, index) => {
            const Icon = step.icon;
            const isActive = step.status === 'active';

            return (
              <div key={step.id} className="flex gap-3">
                <div className="flex flex-col items-center">
                  <div
                    className={cn(
                      'flex h-8 w-8 items-center justify-center rounded-full border',
                      isActive
                        ? 'border-primary/40 bg-primary/10 text-primary'
                        : 'border-emerald-200 bg-emerald-50 text-emerald-600'
                    )}
                  >
                    {isActive ? <Loader2 className="h-4 w-4 animate-spin" /> : <Icon className="h-4 w-4" />}
                  </div>
                  {index < steps.length - 1 && <div className="mt-1 h-8 w-px bg-border" />}
                </div>
                <div className="min-w-0 flex-1 pt-1">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-medium text-foreground">{step.title}</p>
                    {isActive ? (
                      <Badge variant="outline" className="text-[11px] text-primary">In progress</Badge>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs text-emerald-600">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Complete
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{step.detail}</p>
                </div>
              </div>
            );
          })}
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
}
