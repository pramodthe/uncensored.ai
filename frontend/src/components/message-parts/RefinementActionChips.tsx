import { SlidersHorizontal } from 'lucide-react';

import { GenerativeSection } from '@/features/generative-ui/components/GenerativeSection';
import type { RefinementAction } from '@/features/generative-ui/types';

interface RefinementActionChipsProps {
  actions: RefinementAction[];
  onAction: (prompt: string) => void;
  variant?: 'chat' | 'generative';
}

export function RefinementActionChips({
  actions,
  onAction,
  variant = 'generative',
}: RefinementActionChipsProps) {
  if (actions.length === 0) {
    return null;
  }

  const content = (
    <div className="flex flex-wrap gap-2">
      {actions.map((action) => (
        <button
          key={action.id}
          type="button"
          onClick={() => onAction(action.prompt)}
          className="rounded-full border border-border bg-background px-3 py-2 text-sm text-foreground transition-colors hover:border-foreground/20 hover:bg-muted/40"
        >
          {action.label}
        </button>
      ))}
    </div>
  );

  if (variant === 'chat') {
    return (
      <section className="space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
          <SlidersHorizontal className="h-3.5 w-3.5" />
          <span>Refine Search</span>
        </div>
        {content}
      </section>
    );
  }

  return (
    <GenerativeSection
      eyebrow={
        <>
          <SlidersHorizontal className="h-4 w-4" />
          <span>Refinements</span>
        </>
      }
      title="Refine this search"
      description="Backend-generated prompts that narrow or reshape the current query."
    >
      {content}
    </GenerativeSection>
  );
}
