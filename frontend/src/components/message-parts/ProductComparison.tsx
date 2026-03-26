import { GitCompareArrows, Sparkles } from 'lucide-react';

import { GenerativeSection } from '@/features/generative-ui/components/GenerativeSection';
import type { ProductComparisonData } from '@/features/generative-ui/types';

interface ProductComparisonProps {
  comparison: ProductComparisonData;
  onFollowup: (prompt: string) => void;
  variant?: 'chat' | 'generative';
}

export function ProductComparison({
  comparison,
  onFollowup,
  variant = 'generative',
}: ProductComparisonProps) {
  if (comparison.items.length === 0) {
    return null;
  }

  const content = (
    <>
      <div className="grid gap-3 md:grid-cols-2">
        {comparison.items.map((item) => (
          <article key={item.name} className="rounded-2xl border border-border bg-background p-4">
            <p className="text-base font-semibold text-foreground">{item.name}</p>
            <div className={variant === 'chat' ? 'mt-3 space-y-2' : 'mt-3 flex flex-wrap gap-2'}>
              {item.highlights.length > 0 ? (
                item.highlights.map((highlight) => (
                  <div
                    key={highlight}
                    className="inline-flex items-center gap-2 rounded-full border border-border px-3 py-1 text-xs text-muted-foreground"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>{highlight}</span>
                  </div>
                ))
              ) : (
                <p className="text-sm text-muted-foreground">
                  Ask a focused follow-up to compare specific criteria.
                </p>
              )}
            </div>
          </article>
        ))}
      </div>

      {comparison.followUpPrompts.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {comparison.followUpPrompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => onFollowup(prompt)}
              className="rounded-full border border-border bg-background px-3 py-2 text-sm text-foreground transition-colors hover:border-foreground/20 hover:bg-muted/40"
            >
              {prompt}
            </button>
          ))}
        </div>
      ) : null}
    </>
  );

  if (variant === 'chat') {
    return (
      <section className="space-y-4 rounded-3xl border border-border bg-card/80 p-4 sm:p-5">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
          <GitCompareArrows className="h-4 w-4" />
          <span>{comparison.title}</span>
        </div>
        {content}
      </section>
    );
  }

  return (
    <GenerativeSection
      eyebrow={
        <>
          <GitCompareArrows className="h-4 w-4" />
          <span>Comparison</span>
        </>
      }
      title={comparison.title}
      description="Structured comparison generated from the assistant tool output."
    >
      {content}
    </GenerativeSection>
  );
}
