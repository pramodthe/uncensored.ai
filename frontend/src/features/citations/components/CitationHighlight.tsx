import type { SourceRef } from '@/features/citations/types';
import { cn } from '@/lib/utils';

interface CitationHighlightProps {
  sources: SourceRef[];
  selectedSourceId?: string;
  onCitationClick: (sourceId: string) => void;
}

export function CitationHighlight({
  sources,
  selectedSourceId,
  onCitationClick
}: CitationHighlightProps) {
  if (!sources || sources.length === 0) {
    return null;
  }

  return (
    <div className="mt-4 border-t border-border/55 pt-5">
      <p className="mb-3 text-[0.82rem] uppercase tracking-[0.16em] text-muted-foreground">
        Sources
      </p>
      <div className="flex flex-wrap gap-2">
        {sources.map((source, index) => (
          <button
            key={source.id}
            className={cn(
              'inline-flex items-center gap-2 rounded-2xl border px-3 py-2 text-[0.95rem] transition-colors',
              selectedSourceId === source.id
                ? 'border-border/65 bg-accent/55 text-foreground'
                : 'border-border/60 bg-paper-elevated text-muted-foreground hover:bg-card hover:text-foreground'
            )}
            onClick={() => onCitationClick(source.id)}
          >
            <span className="font-semibold">[{source.citationIndex ?? index + 1}]</span>
            <span className="truncate max-w-[16rem]">{source.domain}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
