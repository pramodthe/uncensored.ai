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
    <Collapsible open={isUserOpen || Boolean(selectedSourceId)} onOpenChange={setIsUserOpen} className="mt-4 rounded-2xl border border-border bg-card/80">
      <CollapsibleTrigger className="flex w-full items-center justify-between gap-4 px-4 py-3 text-left">
        <div>
          <div className="flex items-center gap-2">
            <LibraryBig className="h-4 w-4 text-primary" />
            <span className="text-sm font-medium text-foreground">Source details</span>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            Expand to inspect the sources behind this answer inline.
          </p>
        </div>
        <ChevronDown className={cn('h-4 w-4 shrink-0 text-muted-foreground transition-transform', (isUserOpen || Boolean(selectedSourceId)) && 'rotate-180')} />
      </CollapsibleTrigger>

      <CollapsibleContent className="border-t border-border px-4 py-4">
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1.3fr)_minmax(260px,0.9fr)]">
          <div className="space-y-3">
            {sortedSources.map((source) => (
              <button
                key={source.id}
                type="button"
                onClick={() => onSelectSource(source.id)}
                className={cn(
                  'w-full rounded-2xl border p-3 text-left transition-colors',
                  selectedSource?.id === source.id
                    ? 'border-primary/40 bg-primary/5'
                    : 'border-border bg-background hover:border-foreground/20'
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

          <div className="rounded-2xl border border-border bg-background p-4">
            {selectedSource ? (
              <div className="space-y-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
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
                  <div className="text-xs text-muted-foreground">{selectedSource.domain}</div>
                  <h4 className="mt-1 text-base font-semibold text-foreground">{selectedSource.title}</h4>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                    {selectedSource.snippet || 'No snippet available for this source.'}
                  </p>
                </div>

                <a
                  href={selectedSource.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm font-medium text-primary hover:underline"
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
