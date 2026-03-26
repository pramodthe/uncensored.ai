import { useMemo, useState } from 'react';
import { ChevronDown, ExternalLink, LibraryBig, Search } from 'lucide-react';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import { cn } from '@/lib/utils';
import type { SourceRef } from '@/features/citations/types';

interface InlineSourcesSectionProps {
  sources: SourceRef[];
  selectedSourceId?: string;
  onSelectSource: (sourceId: string) => void;
}

function getPreviewImage(source: SourceRef) {
  if (source.thumbnail) {
    return source.thumbnail;
  }

  return `https://www.google.com/s2/favicons?domain=${encodeURIComponent(source.domain)}&sz=128`;
}

export function InlineSourcesSection({
  sources,
  selectedSourceId,
  onSelectSource,
}: InlineSourcesSectionProps) {
  const [isUserOpen, setIsUserOpen] = useState(false);

  const sortedSources = useMemo(() => {
    return [...sources].sort((a, b) => (a.citationIndex ?? 0) - (b.citationIndex ?? 0));
  }, [sources]);

  const selectedSource = sortedSources.find((source) => source.id === selectedSourceId) ?? sortedSources[0];

  if (sortedSources.length === 0) {
    return null;
  }

  return (
    <Collapsible
      open={isUserOpen || Boolean(selectedSourceId)}
      onOpenChange={setIsUserOpen}
      className="mt-4 rounded-[1.6rem] border border-border/60 bg-paper-elevated"
    >
      <CollapsibleTrigger className="flex w-full items-center justify-between gap-4 px-4 py-4 text-left">
        <div>
          <div className="flex items-center gap-2">
            <LibraryBig className="h-4 w-4 text-muted-foreground" />
            <span className="font-serif text-[1.35rem] text-foreground">Source details</span>
          </div>
          <p className="mt-1 text-[0.95rem] leading-7 text-muted-foreground">
            Expand to inspect the sources behind this answer inline.
          </p>
        </div>
        <ChevronDown className={cn('h-4 w-4 shrink-0 text-muted-foreground transition-transform', (isUserOpen || Boolean(selectedSourceId)) && 'rotate-180')} />
      </CollapsibleTrigger>

      <CollapsibleContent className="border-t border-border/55 px-4 py-4">
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1.3fr)_minmax(260px,0.9fr)]">
          <div className="space-y-3">
            {sortedSources.map((source) => (
              <button
                key={source.id}
                type="button"
                onClick={() => onSelectSource(source.id)}
                className={cn(
                  'w-full rounded-[1.45rem] border p-3 text-left transition-colors',
                  selectedSource?.id === source.id
                    ? 'border-border/70 bg-accent/40'
                    : 'border-border/60 bg-background/65 hover:bg-card'
                )}
              >
                <div className="flex items-start gap-3">
                  <div className="h-10 w-10 shrink-0 overflow-hidden rounded-xl bg-muted">
                    <img
                      src={getPreviewImage(source)}
                      alt={source.title}
                      loading="lazy"
                      className={cn(
                        'h-full w-full',
                        source.thumbnail ? 'object-cover' : 'object-contain p-2'
                      )}
                    />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                      <span className="font-semibold">[{source.citationIndex ?? '•'}]</span>
                      <span className="truncate">{source.domain}</span>
                    </div>
                    <h3 className="mt-1 text-sm font-semibold leading-snug text-foreground line-clamp-2">
                      {source.title}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-muted-foreground line-clamp-2">
                      {source.snippet}
                    </p>
                  </div>
                </div>
              </button>
            ))}
          </div>

          <div className="rounded-[1.45rem] border border-border/60 bg-background/65 p-4">
            {selectedSource ? (
              <div className="space-y-4">
                <div className="flex items-center gap-2 text-[0.78rem] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                  <Search className="h-3.5 w-3.5" />
                  <span>Selected source</span>
                </div>

                <div className="overflow-hidden rounded-2xl bg-muted">
                  <img
                    src={getPreviewImage(selectedSource)}
                    alt={selectedSource.title}
                    loading="lazy"
                    className={cn(
                      'h-32 w-full',
                      selectedSource.thumbnail ? 'object-cover' : 'object-contain p-6'
                    )}
                  />
                </div>

                <div>
                  <div className="text-[0.88rem] text-muted-foreground">{selectedSource.domain}</div>
                  <h4 className="mt-1 font-serif text-[1.5rem] leading-tight text-foreground">{selectedSource.title}</h4>
                  <p className="mt-2 text-[0.98rem] leading-7 text-muted-foreground">
                    {selectedSource.snippet || 'No snippet available for this source.'}
                  </p>
                </div>

                <a
                  href={selectedSource.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-[0.98rem] text-foreground transition-opacity hover:opacity-70"
                >
                  Open source
                  <ExternalLink className="h-4 w-4" />
                </a>
              </div>
            ) : null}
          </div>
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
}
