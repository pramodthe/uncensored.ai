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
    <div className="mt-4 pt-4 border-t border-border">
      <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3">
        Sources
      </p>
      <div className="flex flex-wrap gap-2">
        {sources.map((source, index) => (
          <button
            key={source.id}
            className={cn(
              'inline-flex items-center gap-2 px-3 py-2 rounded-lg border text-sm transition-colors',
              selectedSourceId === source.id
                ? 'border-primary/40 bg-primary/10 text-primary'
                : 'border-border bg-card text-muted-foreground hover:text-foreground hover:border-foreground/30'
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
