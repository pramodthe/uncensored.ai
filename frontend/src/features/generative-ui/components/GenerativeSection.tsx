import type { ReactNode } from 'react';

import { cn } from '@/lib/utils';

interface GenerativeSectionProps {
  eyebrow?: ReactNode;
  title: ReactNode;
  description?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function GenerativeSection({
  eyebrow,
  title,
  description,
  children,
  className,
}: GenerativeSectionProps) {
  return (
    <section className={cn('space-y-3 rounded-3xl border border-border bg-card/80 p-4 sm:p-5', className)}>
      <div className="space-y-1.5">
        {eyebrow ? (
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
            {eyebrow}
          </div>
        ) : null}
        <div className="space-y-1">
          <div className="text-base font-semibold text-foreground">{title}</div>
          {description ? <p className="text-sm text-muted-foreground">{description}</p> : null}
        </div>
      </div>
      {children}
    </section>
  );
}
